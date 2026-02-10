"""
Servicio de Scoring Híbrido para priorización de decisiones.

Score = prioridad_base + riesgo_caja + urgencia + impacto + confianza_datos

Usado cuando:
- Hay ≥2 candidatos en misma prioridad
- No es P1 (siempre reglas directas)
"""
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
from app.services.decision_catalog import DecisionRule
from app.services.regulatory_guard import calculate_data_quality_score


@dataclass
class ScoringResult:
    """Resultado del scoring de una decisión."""
    decision: DecisionRule
    total_score: float
    components: Dict[str, float]
    

@dataclass
class ScoringConfig:
    """Configuración de pesos para scoring."""
    priority_weight: float = 10.0
    cash_risk_weight: float = 8.0
    urgency_weight: float = 5.0
    impact_weight: float = 4.0
    data_quality_weight: float = 3.0
    type_weight: float = 2.0


# Configuración por defecto
DEFAULT_CONFIG = ScoringConfig()


def calculate_priority_score(decision: DecisionRule, config: ScoringConfig) -> float:
    """
    Score por prioridad base.
    P1=40, P2=30, P3=20, P4=10
    """
    priority_map = {1: 40, 2: 30, 3: 20, 4: 10}
    return priority_map.get(decision.priority, 0)


def calculate_cash_risk_score(context: Dict, config: ScoringConfig) -> float:
    """
    Score por riesgo de caja.
    Más alto si caja < mínimo seguro.
    """
    cash_now = context.get("cash_now", 0) or 0
    cash_min = context.get("cash_min_safe", 0) or 0
    
    if cash_min <= 0:
        return 0
    
    ratio = cash_now / cash_min
    
    if ratio < 0.3:
        return 25  # Crítico
    elif ratio < 0.5:
        return 20  # Muy bajo
    elif ratio < 0.7:
        return 15  # Bajo
    elif ratio < 1.0:
        return 10  # Moderado
    else:
        return 0   # OK


def calculate_urgency_score(decision: DecisionRule, context: Dict, config: ScoringConfig) -> float:
    """
    Score por urgencia basado en categoría y contexto.
    """
    urgency_by_category = {
        "caja": 15,
        "stock": 10,
        "compras": 8,
        "precios": 8,
        "gastos": 12,
        "proveedores": 6,
        "empleados": 10,
        "marketing": 4,
        "integraciones": 2,
    }
    
    base_urgency = urgency_by_category.get(decision.category, 5)
    
    # Bonus por contexto
    # Si hay inflación alta, aumentar urgencia de precios
    if decision.category == "precios":
        inflacion = context.get("inflacion_mensual", 0) or 0
        if inflacion > 10:
            base_urgency += 5
    
    # Si hay productos sin stock, aumentar urgencia de compras
    if decision.category == "compras":
        products = context.get("products", [])
        if products:
            sin_stock = sum(1 for p in products if (p.get("stock_current", 0) or 0) <= 0)
            if sin_stock > 0:
                base_urgency += min(sin_stock * 2, 10)
    
    return base_urgency


def calculate_impact_score(decision: DecisionRule, config: ScoringConfig) -> float:
    """
    Score por nivel de impacto de la decisión.
    """
    impact_map = {
        "critico": 20,
        "alto": 15,
        "normal": 10,
        "bajo": 5,
    }
    return impact_map.get(decision.impact, 5)


def calculate_type_score(decision: DecisionRule, config: ScoringConfig) -> float:
    """
    Score por tipo de decisión.
    A (hacer) > B (elegir) > C (derivar)
    """
    type_map = {
        "A": 15,
        "B": 10,
        "C": 5,
    }
    return type_map.get(decision.type, 5)


def score_decision(
    decision: DecisionRule,
    context: Dict,
    config: Optional[ScoringConfig] = None
) -> ScoringResult:
    """
    Calcula el score total de una decisión.
    
    Returns:
        ScoringResult con score total y componentes individuales
    """
    cfg = config or DEFAULT_CONFIG
    
    components = {
        "priority": calculate_priority_score(decision, cfg),
        "cash_risk": calculate_cash_risk_score(context, cfg),
        "urgency": calculate_urgency_score(decision, context, cfg),
        "impact": calculate_impact_score(decision, cfg),
        "type": calculate_type_score(decision, cfg),
        "data_quality": calculate_data_quality_score(context) * cfg.data_quality_weight,
    }
    
    total = sum(components.values())
    
    return ScoringResult(
        decision=decision,
        total_score=total,
        components=components,
    )


def rank_decisions(
    decisions: List[DecisionRule],
    context: Dict,
    config: Optional[ScoringConfig] = None,
    top_n: int = 2
) -> List[ScoringResult]:
    """
    Rankea una lista de decisiones por score.
    
    Args:
        decisions: Lista de decisiones candidatas
        context: Contexto del negocio
        config: Configuración de scoring
        top_n: Número de top decisiones a retornar
        
    Returns:
        Lista ordenada de ScoringResult (mayor score primero)
    """
    if not decisions:
        return []
    
    scored = [score_decision(d, context, config) for d in decisions]
    scored.sort(key=lambda x: x.total_score, reverse=True)
    
    return scored[:top_n]


def should_use_scoring(
    candidates: List[DecisionRule],
    has_p1: bool
) -> bool:
    """
    Determina si se debe usar scoring para desempatar.
    
    Returns:
        True si hay múltiples candidatos y no hay P1
    """
    if has_p1:
        return False  # P1 siempre gana por reglas
    
    if len(candidates) < 2:
        return False  # No hay empate
    
    # Verificar si hay candidatos en la misma prioridad
    priorities = [c.priority for c in candidates]
    if len(set(priorities)) == len(priorities):
        return False  # Todas prioridades distintas, usar orden natural
    
    return True


def explain_score(result: ScoringResult) -> str:
    """
    Genera una explicación legible del score.
    """
    components = result.components
    explanation = []
    
    if components["priority"] >= 30:
        explanation.append("alta prioridad")
    
    if components["cash_risk"] >= 15:
        explanation.append("riesgo de caja")
    
    if components["urgency"] >= 10:
        explanation.append("urgente")
    
    if components["impact"] >= 15:
        explanation.append("alto impacto")
    
    if not explanation:
        explanation.append("score balanceado")
    
    return f"Score {result.total_score:.1f}: {', '.join(explanation)}"
