"""
Motor de decisiones con arquitectura en capas (Decision Stack v1).

Flujo:
- Capa 0: Guardia Regulatoria (hard rules - NUNCA ML)
- Capa 1: Clasificación de intención (spaCy + keywords)
- Capa 2: Motor de reglas (catálogo determinístico)
- Capa 3: Scoring y priorización
- Capa 4: ML liviano (cuando haya datos suficientes)
"""

from datetime import date
from typing import Dict, List, Optional, Any
import logging

from app.services.decision_catalog import (
    DECISION_CATALOG,
    DecisionRule,
    detect_intent_category,
    get_decisions_by_category,
)
from app.services.external_data import enrich_context_with_external_data
from app.services.regulatory_guard import (
    regulatory_guard,
    calculate_data_quality_score,
    RegulatoryResult,
    DERIVATION_MESSAGES,
)

logger = logging.getLogger(__name__)

PRIORITY_ORDER = ["caja", "operacion", "orden", "mejora"]

FOLLOWUP_BY_CATEGORY = {
    "stock": (
        "Para ayudarte con stock necesito un mini inventario: "
        "producto, stock actual, stock minimo y ultima venta de los principales."
    ),
    "precios": (
        "Para ayudarte con precios necesito por producto: "
        "costo unitario, precio de venta y cuales son los mas vendidos."
    ),
    "marketing": (
        "Perfecto, vamos con marketing. Decime: objetivo (mas clientes o mayor ticket), "
        "canal principal (local, Instagram, WhatsApp) y presupuesto semanal."
    ),
}

MISSING_FIELDS_BY_CATEGORY = {
    "stock": ["products", "stock_now", "stock_min", "last_sale"],
    "precios": ["products", "unit_cost", "unit_price"],
    "marketing": ["objetivo_marketing", "canal_principal", "presupuesto_semanal"],
}


# Configuración para ML router
ML_CONFIG = {
    "min_executions_for_ml": 300,  # Mínimo de ejecuciones globales para activar ML
    "min_data_quality": 0.6,  # Calidad mínima de datos para usar ML
}


def evaluate_all_rules(context: Dict) -> List[DecisionRule]:
    """
    Capa 2: Evalúa todas las reglas del catálogo y retorna las que aplican.
    """
    applicable = []
    
    for rule in DECISION_CATALOG:
        try:
            if rule.evaluate(context):
                applicable.append(rule)
        except Exception as e:
            logger.warning(f"Error evaluando regla {rule.code}: {e}")
    
    return applicable


def filter_by_priority(decisions: List[DecisionRule]) -> List[DecisionRule]:
    """
    Capa 3: Aplica regla de bloqueo por P1 y ordena por prioridad.
    Si hay prioridad 1, bloquea todas las demás.
    """
    if not decisions:
        return []
    
    # Ordenar por prioridad (1 es más alta)
    sorted_decisions = sorted(decisions, key=lambda d: d.priority)
    
    # Si la primera decisión es prioridad 1, bloquear todas las demás
    if sorted_decisions[0].priority == 1:
        return [sorted_decisions[0]]
    
    return sorted_decisions


def calculate_decision_score(decision: DecisionRule, context: Dict) -> float:
    """
    Capa 3: Scoring híbrido para desempate.
    
    score = prioridad_base + riesgo_caja + urgencia + impacto + confianza_datos
    """
    score = 0.0
    
    # Prioridad base (invertido: P1=40, P2=30, P3=20, P4=10)
    priority_scores = {1: 40, 2: 30, 3: 20, 4: 10}
    score += priority_scores.get(decision.priority, 0)
    
    # Riesgo de caja (si aplica)
    cash_now = context.get("cash_now", 0) or 0
    cash_min = context.get("cash_min_safe", 0) or 0
    if cash_min > 0 and cash_now < cash_min:
        cash_ratio = cash_now / cash_min
        if cash_ratio < 0.5:
            score += 20  # Riesgo crítico
        elif cash_ratio < 0.8:
            score += 10  # Riesgo moderado
    
    # Impacto estimado
    impact_scores = {"critico": 15, "alto": 10, "normal": 5, "bajo": 2}
    score += impact_scores.get(decision.impact, 0)
    
    # Tipo de decisión (A requiere acción inmediata)
    type_scores = {"A": 10, "B": 5, "C": 2}
    score += type_scores.get(decision.type, 0)
    
    # Confianza en datos
    data_quality = calculate_data_quality_score(context)
    score += data_quality * 5
    
    return score


def create_regulatory_derivation(result: RegulatoryResult) -> Dict:
    """
    Crea decisión Tipo C para derivación regulatoria.
    """
    derivation_desc = DERIVATION_MESSAGES.get(
        result.derivation_type, 
        "Derivar a profesional especializado"
    )
    
    return {
        "week_start": date.today(),
        "decision_code": f"C00_REGULATORY_{result.derivation_type.upper() if result.derivation_type else 'GENERIC'}",
        "decision_type": "C",
        "priority_level": 4,
        "impact_level": "normal",
        "rule": "Tema regulatorio/sensible detectado - derivar a profesional.",
        "diagnosis": result.agent_message or derivation_desc,
        "risk_if_no_action": "Actuar sin asesoramiento profesional en temas sensibles.",
        "expected_benefit": "Cumplimiento normativo y tranquilidad.",
        "option_1": None,
        "option_2": None,
        "do_not_do": {"text": "Improvisar en temas legales, impositivos o financieros"},
        "priority_order": PRIORITY_ORDER,
        "_regulatory_blocked": True,
        "_regulatory_reason": result.reason,
        "_regulatory_derivation": result.derivation_type,
    }


def create_default_derivation(message: str = "") -> Dict:
    """
    Crea una decisión de derivación por defecto cuando no hay reglas aplicables.
    """
    return {
        "week_start": date.today(),
        "decision_code": "C99_DEFAULT_DERIVATION",
        "decision_type": "C",
        "priority_level": 4,
        "impact_level": "normal",
        "rule": "Si no hay urgencias claras, ordenar información antes de actuar.",
        "diagnosis": "Necesito más datos para darte una recomendación específica.",
        "risk_if_no_action": "Tomar decisiones sin información suficiente.",
        "expected_benefit": "Mejor foco y menos errores operativos.",
        "option_1": None,
        "option_2": None,
        "do_not_do": None,
        "priority_order": PRIORITY_ORDER,
    }


def decision_engine(context: Dict, message: str, forced_category: Optional[str] = None) -> Dict:
    """
    Motor de decisiones principal con arquitectura en capas.
    
    Flujo:
    0. Capa 0: Guardia Regulatoria (AFIP, legal, inversiones) → siempre primero
    1. Capa 1: Detectar intención desde mensaje
    2. Capa 2: Evaluar reglas aplicables
    3. Capa 3: Scoring y priorización
    4. Retornar decisión con metadata para logging
    
    Args:
        context: Diccionario con datos del negocio
        message: Mensaje del usuario
    
    Returns:
        Diccionario con la decisión generada + metadata
    """
    if context is None:
        context = {}
    
    # Inicializar metadata para logging
    decision_metadata = {
        "_intent_category": None,
        "_intent_confidence": None,
        "_candidates_count": 0,
        "_candidates_codes": [],
        "_selected_reason": None,
        "_data_quality_score": 0.0,
        "_regulatory_blocked": False,
        "_ml_used": False,
    }
    
    # === CAPA 0: GUARDIA REGULATORIA ===
    # Detectar intención primero para validar datos mínimos
    intent_category = (forced_category or detect_intent_category(message))
    if intent_category:
        intent_category = intent_category.lower()
    decision_metadata["_intent_category"] = intent_category
    
    regulatory_result = regulatory_guard(message, context, intent_category)
    
    if regulatory_result.blocked:
        if regulatory_result.missing_data:
            # Faltan datos - pedir al usuario
            return {
                "missing_data": True,
                "agent_message": regulatory_result.agent_message,
                "missing_fields": regulatory_result.missing_fields,
                **decision_metadata,
            }
        else:
            # Tema regulatorio - derivar
            return create_regulatory_derivation(regulatory_result)
    
    # Calcular calidad de datos
    data_quality = calculate_data_quality_score(context)
    decision_metadata["_data_quality_score"] = data_quality
    
    # === CAPA 1: CLASIFICACIÓN DE INTENCIÓN ===
    # Ya detectada arriba (spaCy + keywords)
    
    # Categorías que NO requieren datos de caja/ventas
    categories_without_cash_requirement = [
        "integraciones", "atencion", "procesos", "marketing", 
        "informacion", "foco", "logistica"
    ]
    
    # Validar datos mínimos SOLO para categorías que lo requieren
    requires_cash_data = intent_category not in categories_without_cash_requirement
    
    if requires_cash_data:
        missing = []
        if context.get("cash_now") is None:
            missing.append("caja disponible")
        if context.get("sales_daily_avg") is None:
            missing.append("ventas diarias promedio")
        
        if missing:
            return {
                "missing_data": True,
                "agent_message": f"Para ayudarte con {intent_category or 'esto'} necesito: {', '.join(missing)}. "
                                 f"Decime por ejemplo: 'Tengo $50000 en caja y vendo $15000 por día'",
                "missing_fields": missing,
                **decision_metadata,
            }
    
    # Enriquecer contexto con datos económicos externos
    try:
        context = enrich_context_with_external_data(context)
    except Exception:
        pass
    
    # === CAPA 2: MOTOR DE REGLAS ===
    applicable_decisions = evaluate_all_rules(context)
    
    # Logging de candidatos
    decision_metadata["_candidates_count"] = len(applicable_decisions)
    decision_metadata["_candidates_codes"] = [d.code for d in applicable_decisions[:10]]
    
    # Filtrar por categoría si hay intención clara
    if intent_category and applicable_decisions:
        category_decisions = [
            d for d in applicable_decisions
            if d.category == intent_category
        ]
        if category_decisions:
            applicable_decisions = category_decisions
        else:
            followup = FOLLOWUP_BY_CATEGORY.get(intent_category)
            if followup:
                return {
                    "missing_data": True,
                    "agent_message": followup,
                    "missing_fields": MISSING_FIELDS_BY_CATEGORY.get(intent_category, []),
                    **decision_metadata,
                }
    
    # === CAPA 3: SCORING Y PRIORIZACIÓN ===
    prioritized_decisions = filter_by_priority(applicable_decisions)
    
    if not prioritized_decisions:
        return {
            **create_default_derivation(message),
            **decision_metadata,
        }
    
    # Si hay una sola decisión o P1, usar directamente
    if len(prioritized_decisions) == 1 or prioritized_decisions[0].priority == 1:
        decision = prioritized_decisions[0]
        decision_metadata["_selected_reason"] = "priority_1" if decision.priority == 1 else "single_candidate"
    else:
        # Calcular scores para desempate
        scored = []
        for d in prioritized_decisions:
            score = calculate_decision_score(d, context)
            scored.append((d, score))
        
        # Ordenar por score descendente
        scored.sort(key=lambda x: x[1], reverse=True)
        decision = scored[0][0]
        decision_metadata["_selected_reason"] = "highest_score"
        decision_metadata["_scoring_details"] = {
            "selected_score": scored[0][1],
            "runner_up_score": scored[1][1] if len(scored) > 1 else None,
        }
    
    # Crear respuesta con metadata
    decision_data = decision.create_decision(context)
    decision_data["week_start"] = date.today()
    decision_data["priority_order"] = PRIORITY_ORDER
    
    # Agregar metadata para logging
    decision_data.update(decision_metadata)
    
    return decision_data


def get_decision_summary(context: Dict) -> Dict:
    """
    Retorna un resumen de todas las decisiones aplicables por categoría.
    Útil para dashboards o vistas de resumen.
    """
    applicable = evaluate_all_rules(context)
    
    summary = {
        "total_applicable": len(applicable),
        "by_priority": {
            1: len([d for d in applicable if d.priority == 1]),
            2: len([d for d in applicable if d.priority == 2]),
            3: len([d for d in applicable if d.priority == 3]),
            4: len([d for d in applicable if d.priority == 4]),
        },
        "by_type": {
            "A": len([d for d in applicable if d.type == "A"]),
            "B": len([d for d in applicable if d.type == "B"]),
            "C": len([d for d in applicable if d.type == "C"]),
        },
        "by_category": {},
        "highest_priority": None,
        "data_quality_score": calculate_data_quality_score(context),
    }
    
    # Agrupar por categoría
    for decision in applicable:
        cat = decision.category
        if cat not in summary["by_category"]:
            summary["by_category"][cat] = []
        summary["by_category"][cat].append({
            "code": decision.code,
            "name": decision.name,
            "priority": decision.priority,
            "type": decision.type,
        })
    
    # Decisión de mayor prioridad
    if applicable:
        prioritized = filter_by_priority(applicable)
        if prioritized:
            highest = prioritized[0]
            summary["highest_priority"] = {
                "code": highest.code,
                "name": highest.name,
                "priority": highest.priority,
                "type": highest.type,
                "category": highest.category,
            }
    
    return summary


def should_use_ml(context: Dict, candidates_count: int, total_executions: int) -> bool:
    """
    Decide si usar ML para scoring/ranking.
    Solo se usa cuando:
    - Hay ≥2 candidatos en misma prioridad
    - No hay P1 (siempre reglas)
    - data_quality >= 0.6
    - total_executions >= 300
    """
    if candidates_count < 2:
        return False
    
    data_quality = calculate_data_quality_score(context)
    if data_quality < ML_CONFIG["min_data_quality"]:
        return False
    
    if total_executions < ML_CONFIG["min_executions_for_ml"]:
        return False
    
    return True
