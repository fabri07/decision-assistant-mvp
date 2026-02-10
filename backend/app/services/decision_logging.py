"""
Servicio de logging de decisiones para entrenamiento ML.
Registra decisiones mostradas, candidatos evaluados, y resultados.
"""
from datetime import datetime
from typing import Dict, Optional, Any
from sqlalchemy.orm import Session

from app.modelo import DecisionLog, Authorization


def log_decision_shown(
    db: Session,
    business_id: str,
    decision_data: Dict,
    user_message: Optional[str] = None,
    context: Optional[Dict] = None,
) -> DecisionLog:
    """
    Registra una decisión mostrada al usuario para tracking y ML.
    
    Args:
        db: Sesión de base de datos
        business_id: ID del negocio
        decision_data: Datos de la decisión (output de decision_engine)
        user_message: Mensaje original del usuario
        context: Contexto del negocio usado para la decisión
        
    Returns:
        DecisionLog creado
    """
    log = DecisionLog(
        business_id=business_id,
        user_message=user_message,
        
        # Intención
        detected_intent=decision_data.get("_intent_category"),
        intent_confidence=decision_data.get("_intent_confidence"),
        
        # Candidatos evaluados
        candidates_count=decision_data.get("_candidates_count", 0),
        candidates_codes=decision_data.get("_candidates_codes"),
        
        # Decisión seleccionada
        selected_decision_code=decision_data.get("decision_code"),
        selected_reason=decision_data.get("_selected_reason"),
        
        # Scoring
        scoring_details=decision_data.get("_scoring_details"),
        
        # Guardia regulatoria
        regulatory_blocked=decision_data.get("_regulatory_blocked", False),
        regulatory_reason=decision_data.get("_regulatory_reason"),
        regulatory_derivation=decision_data.get("_regulatory_derivation"),
        
        # ML
        ml_used=decision_data.get("_ml_used", False),
        
        # Calidad de datos
        data_quality_score=decision_data.get("_data_quality_score"),
        
        # Snapshot del contexto (sin datos sensibles)
        context_snapshot=_sanitize_context(context) if context else None,
    )
    
    db.add(log)
    db.commit()
    db.refresh(log)
    
    return log


def _sanitize_context(context: Dict) -> Dict:
    """
    Elimina datos sensibles del contexto antes de guardar.
    """
    if not context:
        return {}
    
    # Campos seguros para loguear
    safe_fields = [
        "archetype", "employees", "cash_now", "cash_min_safe",
        "sales_daily_avg", "rent_month", "utilities_month",
        "owner_withdrawals_month", "onboarding_step", "onboarding_completed",
        "inflacion_mensual", "dolar_blue", "dolar_oficial",
    ]
    
    return {k: context.get(k) for k in safe_fields if k in context}


def create_authorization_with_context(
    db: Session,
    decision_id: str,
    user_id: str,
    chosen_option: str,
    context: Optional[Dict] = None,
    data_quality_score: Optional[float] = None,
) -> Authorization:
    """
    Crea una Authorization con el contexto para ML training.
    """
    auth = Authorization(
        decision_id=decision_id,
        user_id=user_id,
        chosen_option=chosen_option,
        context_snapshot=_sanitize_context(context) if context else None,
        data_quality_score=data_quality_score,
    )
    
    db.add(auth)
    db.commit()
    db.refresh(auth)
    
    return auth


def record_outcome(
    db: Session,
    authorization_id: str,
    outcome_delta: Dict,
) -> None:
    """
    Registra el resultado observado después de ejecutar una decisión.
    Usado para feedback loop y entrenamiento de modelos.
    
    Args:
        authorization_id: ID de la Authorization
        outcome_delta: Cambios observados, e.g. {"cash_delta": 5000, "sales_delta": 10}
    """
    auth = db.query(Authorization).filter(Authorization.id == authorization_id).first()
    if auth:
        auth.outcome_measured = True
        auth.outcome_delta = outcome_delta
        auth.outcome_measured_at = datetime.utcnow()
        db.commit()


def get_training_stats(db: Session) -> Dict:
    """
    Obtiene estadísticas para decidir si activar ML.
    """
    total_authorizations = db.query(Authorization).count()
    executed_authorizations = db.query(Authorization).filter(
        Authorization.executed == True
    ).count()
    
    total_logs = db.query(DecisionLog).count()
    ml_ready = total_authorizations >= 300
    
    return {
        "total_authorizations": total_authorizations,
        "executed_authorizations": executed_authorizations,
        "execution_rate": executed_authorizations / total_authorizations if total_authorizations > 0 else 0,
        "total_decision_logs": total_logs,
        "ml_ready": ml_ready,
        "threshold_for_ml": 300,
    }
