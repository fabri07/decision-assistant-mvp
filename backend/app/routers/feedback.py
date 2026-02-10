"""
API Router para feedback de decisiones.
Endpoints para que usuarios califiquen decisiones como Good/Bad.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional

from app.database import get_db
from app.services.feedback_service import (
    submit_feedback,
    get_feedback_stats,
    get_decision_performance,
    get_training_data_with_rewards,
)

router = APIRouter(prefix="/feedback", tags=["feedback"])


# Schemas
class FeedbackRequest(BaseModel):
    authorization_id: str
    rating: str  # 'good' o 'bad'
    comment: Optional[str] = None


class FeedbackResponse(BaseModel):
    success: bool
    authorization_id: Optional[str] = None
    rating: Optional[str] = None
    reward_signal: Optional[float] = None
    error: Optional[str] = None


class FeedbackStatsResponse(BaseModel):
    total_feedbacks: int
    good_count: int
    bad_count: int
    good_rate: float
    bad_rate: float
    avg_reward_signal: float


# Endpoints

@router.post("/rate", response_model=FeedbackResponse)
def rate_decision(
    request: FeedbackRequest,
    db: Session = Depends(get_db),
):
    """
    Califica una decisión como Good o Bad.
    
    El feedback se usa para:
    1. Mejorar los modelos ML (reinforcement learning)
    2. Identificar decisiones que necesitan ajuste
    3. Medir satisfacción del usuario
    """
    if request.rating not in ("good", "bad"):
        raise HTTPException(
            status_code=400,
            detail="Rating debe ser 'good' o 'bad'"
        )
    
    result = submit_feedback(
        db=db,
        authorization_id=request.authorization_id,
        rating=request.rating,
        comment=request.comment,
    )
    
    if not result["success"]:
        raise HTTPException(status_code=404, detail=result["error"])
    
    return FeedbackResponse(**result)


@router.get("/stats", response_model=FeedbackStatsResponse)
def get_stats(
    business_id: Optional[str] = None,
    db: Session = Depends(get_db),
):
    """
    Obtiene estadísticas de feedback.
    """
    return get_feedback_stats(db, business_id)


@router.get("/decision/{decision_code}/performance")
def decision_performance(
    decision_code: str,
    db: Session = Depends(get_db),
):
    """
    Obtiene performance de un tipo de decisión.
    Útil para identificar decisiones que necesitan revisión.
    """
    return get_decision_performance(db, decision_code)


@router.get("/training-data")
def get_rl_training_data(
    db: Session = Depends(get_db),
):
    """
    Obtiene datos de entrenamiento con reward signals para RL.
    Usado internamente por los modelos ML.
    """
    data = get_training_data_with_rewards(db)
    return {
        "count": len(data),
        "data": data[:100],  # Limitar preview
        "has_more": len(data) > 100,
    }
