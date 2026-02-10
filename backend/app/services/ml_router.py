"""
ML Router - Decide cuándo usar ML vs reglas.

Umbrales ajustados (acelerado):
- Mínimo 100 ejecuciones (en lugar de 300)
- data_quality >= 0.5
- No P1 (siempre reglas)
"""
from typing import Dict, Optional, NamedTuple
from dataclasses import dataclass
from sqlalchemy.orm import Session

from app.services.regulatory_guard import calculate_data_quality_score


@dataclass
class MLRouterConfig:
    """Configuración del router ML."""
    min_executions_for_ml: int = 100  # Acelerado de 300 a 100
    min_data_quality: float = 0.5
    min_candidates_for_ranking: int = 2
    min_confidence_threshold: float = 0.6


# Configuración por defecto acelerada
DEFAULT_CONFIG = MLRouterConfig()


class MLDecision(NamedTuple):
    """Decisión del router sobre qué ML usar."""
    use_intent_ml: bool
    use_ranking_ml: bool
    use_execution_predictor: bool
    use_impact_estimator: bool
    reason: str


def get_execution_count(db: Session) -> int:
    """
    Obtiene el conteo total de ejecuciones para ML.
    """
    from app.models import Authorization
    return db.query(Authorization).filter(
        Authorization.executed == True
    ).count()


def get_authorization_stats(db: Session) -> Dict:
    """
    Obtiene estadísticas para decidir capacidades ML.
    """
    from app.models import Authorization, DecisionLog
    
    total_auth = db.query(Authorization).count()
    executed_auth = db.query(Authorization).filter(
        Authorization.executed == True
    ).count()
    
    # Autorizaciones con feedback de resultado
    with_outcome = db.query(Authorization).filter(
        Authorization.outcome_measured == True
    ).count()
    
    total_logs = db.query(DecisionLog).count()
    
    return {
        "total_authorizations": total_auth,
        "executed_authorizations": executed_auth,
        "authorizations_with_outcome": with_outcome,
        "total_decision_logs": total_logs,
        "execution_rate": executed_auth / total_auth if total_auth > 0 else 0,
    }


def should_use_ml(
    context: Dict,
    candidates_count: int,
    has_p1: bool,
    db: Optional[Session] = None,
    config: Optional[MLRouterConfig] = None,
) -> MLDecision:
    """
    Decide qué componentes ML usar.
    
    Args:
        context: Datos del negocio
        candidates_count: Número de decisiones candidatas
        has_p1: Si hay una decisión P1
        db: Sesión de DB para contar ejecuciones
        config: Configuración del router
        
    Returns:
        MLDecision indicando qué ML usar
    """
    cfg = config or DEFAULT_CONFIG
    
    # 1. Nunca ML para P1
    if has_p1:
        return MLDecision(
            use_intent_ml=False,
            use_ranking_ml=False,
            use_execution_predictor=False,
            use_impact_estimator=False,
            reason="p1_always_rules",
        )
    
    # 2. Verificar calidad de datos
    data_quality = calculate_data_quality_score(context)
    if data_quality < cfg.min_data_quality:
        return MLDecision(
            use_intent_ml=True,  # Intent ML siempre puede ayudar
            use_ranking_ml=False,
            use_execution_predictor=False,
            use_impact_estimator=False,
            reason="low_data_quality",
        )
    
    # 3. Verificar ejecuciones disponibles
    execution_count = 0
    if db:
        try:
            execution_count = get_execution_count(db)
        except Exception:
            pass
    
    has_enough_data = execution_count >= cfg.min_executions_for_ml
    
    # 4. Decidir componentes
    use_ranking = (
        has_enough_data and 
        candidates_count >= cfg.min_candidates_for_ranking
    )
    
    use_predictor = has_enough_data and execution_count >= 50
    use_impact = has_enough_data and execution_count >= 100
    
    return MLDecision(
        use_intent_ml=True,  # Siempre intent
        use_ranking_ml=use_ranking,
        use_execution_predictor=use_predictor,
        use_impact_estimator=use_impact,
        reason=f"ml_enabled_with_{execution_count}_executions",
    )


def get_ml_status(db: Session, config: Optional[MLRouterConfig] = None) -> Dict:
    """
    Retorna estado del sistema ML para dashboards.
    """
    cfg = config or DEFAULT_CONFIG
    stats = get_authorization_stats(db)
    
    executions = stats["executed_authorizations"]
    
    return {
        "thresholds": {
            "min_executions": cfg.min_executions_for_ml,
            "min_data_quality": cfg.min_data_quality,
        },
        "current": {
            "executions": executions,
            "has_enough_for_basic_ml": executions >= 50,
            "has_enough_for_ranking": executions >= cfg.min_executions_for_ml,
            "has_enough_for_impact": executions >= 100,
        },
        "models_available": {
            "intent_classifier": True,  # Siempre disponible
            "ranking_model": executions >= cfg.min_executions_for_ml,
            "execution_predictor": executions >= 50,
            "impact_estimator": executions >= 100,
        },
        "stats": stats,
    }
