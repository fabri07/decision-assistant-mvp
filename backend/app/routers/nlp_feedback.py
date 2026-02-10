"""
Router para feedback y corrección del NLP.
Implementa el loop de aprendizaje: usuario corrige → datos para entrenamiento.
"""

from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.modelo import NLPPrediction


router = APIRouter(prefix="/nlp", tags=["nlp"])


# =============================================================================
# SCHEMAS
# =============================================================================

class NLPPredictionCreate(BaseModel):
    """Crear una predicción NLP (llamado internamente desde chat)."""
    business_id: Optional[str] = None
    original_text: str
    normalized_text: Optional[str] = None
    predicted_category: Optional[str] = None
    confidence_score: Optional[float] = None
    all_scores: Optional[dict] = None
    extracted_money: Optional[List[float]] = None
    extracted_daily: Optional[float] = None
    method_used: Optional[str] = None


class NLPCorrectionRequest(BaseModel):
    """Corrección del usuario cuando confianza < 0.5."""
    prediction_id: str
    corrected_category: str


class CategoryConfirmRequest(BaseModel):
    """Confirmar la categoría sugerida."""
    prediction_id: str
    confirmed: bool  # True = categoría era correcta


class NLPPredictionOut(BaseModel):
    model_config = {"from_attributes": True}
    
    id: str
    original_text: str
    predicted_category: Optional[str]
    confidence_score: Optional[float]
    user_corrected: bool
    corrected_category: Optional[str]
    created_at: datetime


class LowConfidenceResponse(BaseModel):
    """Respuesta cuando confianza < 0.5, preguntando al usuario."""
    needs_confirmation: bool
    prediction_id: str
    suggested_category: Optional[str]
    confidence: float
    top_categories: List[dict]  # [{category: str, score: float}, ...]
    question: str


# =============================================================================
# FUNCIONES AUXILIARES
# =============================================================================

CATEGORY_NAMES_ES = {
    "caja": "💰 Caja/Dinero",
    "stock": "📦 Stock/Inventario", 
    "precios": "🏷️ Precios/Márgenes",
    "operacion": "⚙️ Operación/Personal",
    "ventas": "📈 Ventas",
    "costos": "💸 Gastos/Costos",
    "integraciones": "🔗 Integraciones",
    "atencion": "🎧 Atención al Cliente",
    "marketing": "📢 Marketing/Promos",
    "logistica": "🚚 Logística/Envíos",
    "procesos": "📋 Procesos/SOPs",
    "informacion": "ℹ️ Info Económica",
}


def get_category_display(category: str) -> str:
    """Obtiene nombre amigable de categoría."""
    return CATEGORY_NAMES_ES.get(category, category)


def create_confirmation_question(top_categories: List[dict]) -> str:
    """Crea pregunta para confirmar categoría."""
    if not top_categories:
        return "¿Sobre qué tema es tu consulta?"
    
    options = [
        f"{i+1}. {get_category_display(cat['category'])}"
        for i, cat in enumerate(top_categories[:4])
    ]
    return "No estoy seguro. ¿Tu consulta es sobre?\n" + "\n".join(options)


# =============================================================================
# CRUD
# =============================================================================

def create_prediction(db: Session, data: NLPPredictionCreate) -> NLPPrediction:
    """Guarda una predicción en la base de datos."""
    prediction = NLPPrediction(
        business_id=data.business_id,
        original_text=data.original_text,
        normalized_text=data.normalized_text,
        predicted_category=data.predicted_category,
        confidence_score=data.confidence_score,
        all_scores=data.all_scores,
        extracted_money=data.extracted_money,
        extracted_daily=data.extracted_daily,
        method_used=data.method_used,
    )
    db.add(prediction)
    db.commit()
    db.refresh(prediction)
    return prediction


def correct_prediction(db: Session, prediction_id: str, corrected_category: str) -> NLPPrediction:
    """Actualiza predicción con corrección del usuario."""
    prediction = db.query(NLPPrediction).filter(NLPPrediction.id == prediction_id).first()
    if not prediction:
        raise HTTPException(status_code=404, detail="Predicción no encontrada")
    
    prediction.user_corrected = True
    prediction.corrected_category = corrected_category
    prediction.corrected_at = datetime.utcnow()
    
    db.commit()
    db.refresh(prediction)
    return prediction


def get_training_data(db: Session, min_samples: int = 300) -> dict:
    """Obtiene datos corregidos para entrenamiento."""
    corrected = db.query(NLPPrediction).filter(
        NLPPrediction.user_corrected == True
    ).all()
    
    # Agrupar por categoría
    by_category = {}
    for pred in corrected:
        cat = pred.corrected_category
        if cat not in by_category:
            by_category[cat] = []
        by_category[cat].append({
            "text": pred.original_text,
            "category": cat,
        })
    
    total = len(corrected)
    
    return {
        "total_samples": total,
        "ready_for_training": total >= min_samples,
        "samples_needed": max(0, min_samples - total),
        "by_category": {cat: len(items) for cat, items in by_category.items()},
        "data": by_category if total >= min_samples else None,
    }


# =============================================================================
# ENDPOINTS
# =============================================================================

@router.post("/predictions", response_model=NLPPredictionOut)
def log_prediction(data: NLPPredictionCreate, db: Session = Depends(get_db)):
    """Guarda una predicción NLP para logging/entrenamiento."""
    return create_prediction(db, data)


@router.post("/correct")
def correct_nlp(request: NLPCorrectionRequest, db: Session = Depends(get_db)):
    """Usuario corrige la categoría predicha."""
    prediction = correct_prediction(db, request.prediction_id, request.corrected_category)
    return {
        "message": "Gracias por la corrección! Esto mejora el sistema.",
        "prediction_id": prediction.id,
        "corrected_category": prediction.corrected_category,
    }


@router.post("/confirm")
def confirm_category(request: CategoryConfirmRequest, db: Session = Depends(get_db)):
    """Usuario confirma que la categoría sugerida es correcta."""
    prediction = db.query(NLPPrediction).filter(NLPPrediction.id == request.prediction_id).first()
    if not prediction:
        raise HTTPException(status_code=404, detail="Predicción no encontrada")
    
    if request.confirmed:
        # Confirmar = corregir con la misma categoría predicha
        prediction.user_corrected = True
        prediction.corrected_category = prediction.predicted_category
        prediction.corrected_at = datetime.utcnow()
        db.commit()
    
    return {"message": "Entendido!", "confirmed": request.confirmed}


@router.get("/training-status")
def training_status(db: Session = Depends(get_db)):
    """Estado de datos para entrenamiento."""
    return get_training_data(db)


@router.get("/predictions", response_model=List[NLPPredictionOut])
def list_predictions(
    limit: int = 100,
    only_corrected: bool = False,
    db: Session = Depends(get_db)
):
    """Lista predicciones para revisión/dashboard."""
    query = db.query(NLPPrediction)
    
    if only_corrected:
        query = query.filter(NLPPrediction.user_corrected == True)
    
    return query.order_by(NLPPrediction.created_at.desc()).limit(limit).all()


@router.get("/categories")
def list_categories():
    """Lista categorías disponibles con nombres amigables."""
    return [
        {"id": cat, "name": name}
        for cat, name in CATEGORY_NAMES_ES.items()
    ]
