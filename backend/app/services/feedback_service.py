"""
Servicio de feedback de decisiones.
Permite a usuarios calificar decisiones como Good/Bad para reinforcement learning.
"""
from datetime import datetime
from typing import Optional, Dict, List
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.models import Authorization, Decision, DecisionLog


def submit_feedback(
    db: Session,
    authorization_id: str,
    rating: str,
    comment: Optional[str] = None,
) -> Dict:
    """
    Registra feedback del usuario sobre una decisión.
    
    Args:
        authorization_id: ID de la Authorization
        rating: 'good' o 'bad'
        comment: Comentario opcional
        
    Returns:
        Dict con el resultado
    """
    if rating not in ("good", "bad"):
        return {"success": False, "error": "Rating debe ser 'good' o 'bad'"}
    
    auth = db.query(Authorization).filter(
        Authorization.id == authorization_id
    ).first()
    
    if not auth:
        return {"success": False, "error": "Autorización no encontrada"}
    
    # Guardar feedback
    auth.feedback_rating = rating
    auth.feedback_comment = comment
    auth.feedback_at = datetime.utcnow()
    
    # Calcular reward signal para RL
    # Good = +1.0, Bad = -1.0
    # Ajustado por ejecución y confianza
    base_reward = 1.0 if rating == "good" else -1.0
    
    # Bonus/penalty por ejecución
    if auth.executed:
        # Si ejecutó y fue good, mayor reward. Si ejecutó y fue bad, mayor penalty.
        auth.reward_signal = base_reward * 1.2
    else:
        # Si no ejecutó, reward/penalty moderado
        auth.reward_signal = base_reward * 0.8
    
    # Clamp a [-1, 1]
    auth.reward_signal = max(-1.0, min(1.0, auth.reward_signal))
    
    db.commit()
    
    return {
        "success": True,
        "authorization_id": authorization_id,
        "rating": rating,
        "reward_signal": float(auth.reward_signal),
    }


def get_feedback_stats(db: Session, business_id: Optional[str] = None) -> Dict:
    """
    Obtiene estadísticas de feedback para análisis.
    """
    query = db.query(Authorization).filter(
        Authorization.feedback_rating.isnot(None)
    )
    
    if business_id:
        query = query.join(Decision).filter(Decision.business_id == business_id)
    
    total = query.count()
    good = query.filter(Authorization.feedback_rating == "good").count()
    bad = query.filter(Authorization.feedback_rating == "bad").count()
    
    # Promedio de reward signal
    avg_reward = db.query(
        func.avg(Authorization.reward_signal)
    ).filter(
        Authorization.reward_signal.isnot(None)
    ).scalar() or 0.0
    
    return {
        "total_feedbacks": total,
        "good_count": good,
        "bad_count": bad,
        "good_rate": good / total if total > 0 else 0,
        "bad_rate": bad / total if total > 0 else 0,
        "avg_reward_signal": float(avg_reward),
    }


def get_training_data_with_rewards(db: Session) -> List[Dict]:
    """
    Obtiene datos de entrenamiento con reward signals para RL.
    Usado por los modelos ML.
    """
    auths = db.query(Authorization).filter(
        Authorization.feedback_rating.isnot(None),
        Authorization.context_snapshot.isnot(None),
    ).all()
    
    training_data = []
    
    for auth in auths:
        decision = db.query(Decision).filter(
            Decision.id == auth.decision_id
        ).first()
        
        if decision and auth.context_snapshot:
            training_data.append({
                "authorization_id": auth.id,
                "decision_code": decision.decision_code,
                "decision_type": decision.decision_type,
                "priority_level": decision.priority_level,
                "context": auth.context_snapshot,
                "chosen_option": auth.chosen_option,
                "executed": auth.executed,
                "rating": auth.feedback_rating,
                "reward_signal": float(auth.reward_signal) if auth.reward_signal else 0,
                "data_quality": float(auth.data_quality_score) if auth.data_quality_score else 0.5,
            })
    
    return training_data


def get_decision_performance(db: Session, decision_code: str) -> Dict:
    """
    Obtiene performance de un tipo de decisión específico.
    Útil para identificar decisiones que necesitan ajuste.
    """
    auths = db.query(Authorization).join(Decision).filter(
        Decision.decision_code == decision_code,
        Authorization.feedback_rating.isnot(None),
    ).all()
    
    if not auths:
        return {"decision_code": decision_code, "feedbacks": 0}
    
    good = sum(1 for a in auths if a.feedback_rating == "good")
    bad = sum(1 for a in auths if a.feedback_rating == "bad")
    executed = sum(1 for a in auths if a.executed)
    
    avg_reward = sum(float(a.reward_signal or 0) for a in auths) / len(auths)
    
    return {
        "decision_code": decision_code,
        "feedbacks": len(auths),
        "good": good,
        "bad": bad,
        "good_rate": good / len(auths),
        "execution_rate": executed / len(auths),
        "avg_reward": avg_reward,
        "needs_review": avg_reward < 0,  # Decisiones con reward negativo necesitan revisión
    }
