import logging
import time
from collections import defaultdict

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import Optional, List

from app import crud, schemas
from app.database import get_db
from app.services.decision_engine import decision_engine
from app.services.llm import build_agent_message
from app.services.openai_chat_service import generate_chat_response
from app.models import NLPPrediction

logger = logging.getLogger(__name__)

# Rate limiting simple en memoria: máx 30 mensajes por usuario por minuto
_rate_limits: dict = defaultdict(list)
RATE_LIMIT_MAX = 30
RATE_LIMIT_WINDOW = 60  # segundos


def _check_rate_limit(user_id: str) -> None:
    now = time.time()
    timestamps = _rate_limits[user_id]
    # Limpiar timestamps viejos
    _rate_limits[user_id] = [t for t in timestamps if now - t < RATE_LIMIT_WINDOW]
    if len(_rate_limits[user_id]) >= RATE_LIMIT_MAX:
        raise HTTPException(
            status_code=429,
            detail="Demasiados mensajes. Esperá un momento antes de enviar otro."
        )
    _rate_limits[user_id].append(now)

router = APIRouter(prefix="/chat", tags=["chat"])

# Umbral de confianza para pedir confirmación al usuario
CONFIDENCE_THRESHOLD = 0.5


def log_nlp_prediction(
    db: Session,
    business_id: str,
    original_text: str,
    extracted: dict,
    intent_result: dict,
    method: str
) -> Optional[str]:
    """
    Guarda la predicción NLP para entrenamiento futuro.
    Retorna el prediction_id.
    """
    try:
        prediction = NLPPrediction(
            business_id=business_id,
            original_text=original_text,
            normalized_text=extracted.get("normalized_text"),
            predicted_category=intent_result.get("category") if intent_result else None,
            confidence_score=intent_result.get("confidence") if intent_result else None,
            all_scores=intent_result.get("all_scores") if intent_result else None,
            extracted_money=extracted.get("money"),
            extracted_daily=extracted.get("daily_amount"),
            method_used=method,
        )
        db.add(prediction)
        db.commit()
        db.refresh(prediction)
        return prediction.id
    except Exception:
        return None


def get_top_categories(all_scores: dict, limit: int = 4) -> List[dict]:
    """Obtiene las top categorías ordenadas por score."""
    if not all_scores:
        return []
    sorted_cats = sorted(all_scores.items(), key=lambda x: x[1], reverse=True)
    return [{"category": cat, "score": round(score, 3)} for cat, score in sorted_cats[:limit]]


@router.post("", response_model=schemas.ChatResponse)
def chat(payload: schemas.ChatRequest, db: Session = Depends(get_db)):
    _check_rate_limit(payload.user_id)

    conversation_id = payload.conversation_id
    conversation_title = None
    if not conversation_id:
        if payload.category_hint:
            conversation_title = payload.category_hint.capitalize()
        else:
            conversation_title = (payload.message or "Nueva conversación").strip()[:60]
        conversation = crud.create_conversation(
            db,
            payload.business_id,
            title=conversation_title,
            type="general",
            meta={"category_hint": payload.category_hint} if payload.category_hint else None,
        )
        conversation_id = conversation.id
    else:
        conversation = crud.get_conversation(db, conversation_id)
        if conversation:
            conversation_title = conversation.title

    business = crud.get_business(db, payload.business_id)
    weekly_metric = crud.get_latest_weekly_metric(db, payload.business_id)
    products = crud.get_active_products(db, payload.business_id)

    context = {}
    if business:
        context = {
            "cash_now": float(business.cash_now) if business.cash_now is not None else None,
            "sales_daily_avg": float(business.sales_daily_avg) if business.sales_daily_avg is not None else None,
            "rent_month": float(business.rent_month) if business.rent_month is not None else None,
            "utilities_month": float(business.utilities_month) if business.utilities_month is not None else None,
            "owner_withdrawals_month": float(business.owner_withdrawals_month)
            if business.owner_withdrawals_month is not None
            else None,
            "pain_point": business.pain_point,
            "archetype": business.archetype,
        }

    if weekly_metric and context.get("sales_daily_avg") is None and weekly_metric.sales_total is not None:
        context["sales_daily_avg"] = float(weekly_metric.sales_total) / 7
        context["weekly_sales_total"] = float(weekly_metric.sales_total)
        context["weekly_purchases_total"] = float(weekly_metric.purchases_total) if weekly_metric.purchases_total else None
        context["weekly_expenses_total"] = float(weekly_metric.expenses_total) if weekly_metric.expenses_total else None

    if products:
        product_context = [
            {
                "name": product.name,
                "stock_now": product.stock_now,
                "stock_min": product.stock_min,
                "unit_cost": float(product.unit_cost) if product.unit_cost is not None else None,
                "unit_price": float(product.unit_price) if product.unit_price is not None else None,
                "last_sale": product.last_sale,
            }
            for product in products
        ]
        context["products"] = product_context
        context["top_products"] = [
            {**p, "last_sale": p["last_sale"].isoformat() if p["last_sale"] else None}
            for p in product_context
        ]

    crud.create_message(
        db, 
        payload.business_id, 
        payload.channel, 
        "user", 
        payload.message,
        conversation_id=conversation_id
    )

    # Extraer datos y clasificar usando NLP
    extracted = {}
    intent_result = None
    prediction_id = None
    needs_confirmation = False
    
    try:
        from app.services.nlp_processor import extract_entities, classify_intent
        extracted = extract_entities(payload.message)
        intent_result = classify_intent(payload.message)
        
        # Determinar método usado
        method = "nlp_similarity"  # default
        
        # Auto-completar contexto con datos extraídos del mensaje
        if extracted.get("money"):
            if context.get("cash_now") is None:
                context["cash_now"] = extracted["money"][0]
            elif len(extracted["money"]) > 1 and context.get("sales_daily_avg") is None:
                context["sales_daily_avg"] = extracted["money"][1]
        
        if extracted.get("daily_amount") and context.get("sales_daily_avg") is None:
            context["sales_daily_avg"] = extracted["daily_amount"]
        
        # Logging de predicción para entrenamiento futuro
        prediction_id = log_nlp_prediction(
            db, payload.business_id, payload.message, extracted, intent_result, method
        )
        
        # Verificar si necesitamos confirmación del usuario
        if intent_result and intent_result.get("confidence", 0) < CONFIDENCE_THRESHOLD:
            needs_confirmation = True
    except Exception:
        pass

    decision_payload = decision_engine(
        context,
        payload.message,
        forced_category=payload.category_hint,
    )

    # Enriquecer contexto con datos económicos para OpenAI
    try:
        from app.services.external_data import enrich_context_with_external_data
        context = enrich_context_with_external_data(context)
    except Exception:
        pass

    # Cargar historial de conversación para OpenAI
    conversation_history = []
    if conversation_id:
        prev_messages = crud.get_conversation_messages(db, conversation_id)
        conversation_history = [
            {"role": m.role, "content": m.content}
            for m in prev_messages
        ]

    # Generar respuesta con OpenAI (fallback a local si falla)
    llm_result = generate_chat_response(
        conversation_history=conversation_history,
        context=context,
        decision_payload=decision_payload,
        user_message=payload.message,
    )
    agent_message = llm_result["message"]

    logger.info(
        "Chat response: source=%s tokens=%s latency=%dms",
        llm_result["source"],
        llm_result.get("tokens_used"),
        llm_result.get("latency_ms", 0),
    )

    decision = None
    if not decision_payload.get("missing_data"):
        decision = crud.create_decision(
            db,
            payload.business_id,
            decision_payload["week_start"],
            decision_payload["decision_code"],
            decision_payload["decision_type"],
            decision_payload["priority_level"],
            decision_payload["impact_level"],
            decision_payload["rule"],
            decision_payload["diagnosis"],
            decision_payload["risk_if_no_action"],
            decision_payload["expected_benefit"],
            decision_payload["option_1"],
            decision_payload["option_2"],
            decision_payload["do_not_do"],
            decision_payload.get("blocked_by"),
            decision_payload.get("blocks_lower_until"),
        )

    crud.create_message(
        db,
        payload.business_id,
        payload.channel,
        "assistant",
        agent_message,
        conversation_id=conversation_id
    )

    # Construir respuesta
    response = schemas.ChatResponse(
        agent_message=agent_message,
        decision=decision,
        missing_data=decision_payload.get("missing_data", False),
        missing_fields=decision_payload.get("missing_fields"),
        conversation_id=conversation_id,
        conversation_title=conversation_title,
    )
    
    # Agregar info de confirmación si la confianza es baja
    if needs_confirmation and intent_result:
        response.needs_category_confirmation = True
        response.prediction_id = prediction_id
        response.suggested_category = intent_result.get("category")
        response.category_confidence = intent_result.get("confidence")
        response.top_categories = get_top_categories(intent_result.get("all_scores"))

    return response
