"""
API Router para gestión de modelos ML.
Endpoints para entrenar, evaluar y monitorear modelos.
"""
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, Dict

from app.database import get_db
from app.services.ml_router import get_ml_status, should_use_ml
from app.services.ml.intent_classifier import (
    get_intent_classifier,
    get_training_data_from_db as get_intent_training_data,
)
from app.services.ml.execution_predictor import (
    get_execution_predictor,
    get_training_data_from_db as get_execution_training_data,
)
from app.services.ml.impact_estimator import (
    get_impact_estimator,
    get_training_data_from_db as get_impact_training_data,
)

router = APIRouter(prefix="/ml", tags=["ml"])


# Schemas
class TrainRequest(BaseModel):
    model_type: str  # 'intent', 'execution', 'impact'


class TrainResponse(BaseModel):
    success: bool
    model_type: str
    details: Dict


class MLStatusResponse(BaseModel):
    thresholds: Dict
    current: Dict
    models_available: Dict
    stats: Dict


# Endpoints

@router.get("/status", response_model=MLStatusResponse)
def get_status(db: Session = Depends(get_db)):
    """
    Obtiene el estado de los modelos ML y si están listos para usar.
    """
    return get_ml_status(db)


@router.post("/train", response_model=TrainResponse)
def train_model(
    request: TrainRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    """
    Entrena un modelo ML específico.
    El entrenamiento se ejecuta en background.
    """
    model_type = request.model_type.lower()
    
    if model_type == "intent":
        # Obtener datos de entrenamiento
        texts, labels = get_intent_training_data(db)
        if len(texts) < 10:
            raise HTTPException(
                status_code=400,
                detail=f"Necesitás al menos 10 ejemplos. Tenés {len(texts)}."
            )
        
        # Entrenar
        classifier = get_intent_classifier()
        result = classifier.train(texts, labels)
        
        return TrainResponse(
            success=result.get("trained", False),
            model_type="intent",
            details=result,
        )
    
    elif model_type == "execution":
        training_data = get_execution_training_data(db)
        if len(training_data) < 50:
            raise HTTPException(
                status_code=400,
                detail=f"Necesitás al menos 50 autorizaciones ejecutadas. Tenés {len(training_data)}."
            )
        
        predictor = get_execution_predictor()
        result = predictor.train(training_data)
        
        return TrainResponse(
            success=result.get("trained", False),
            model_type="execution",
            details=result,
        )
    
    elif model_type == "impact":
        training_data = get_impact_training_data(db)
        if len(training_data) < 100:
            raise HTTPException(
                status_code=400,
                detail=f"Necesitás al menos 100 autorizaciones con outcome. Tenés {len(training_data)}."
            )
        
        estimator = get_impact_estimator()
        result = estimator.train(training_data)
        
        return TrainResponse(
            success=result.get("trained", False),
            model_type="impact",
            details=result,
        )
    
    else:
        raise HTTPException(
            status_code=400,
            detail=f"Modelo desconocido: {model_type}. Usar 'intent', 'execution', o 'impact'."
        )


@router.post("/predict/intent")
def predict_intent(
    text: str,
    db: Session = Depends(get_db),
):
    """
    Predice la intención de un texto.
    """
    classifier = get_intent_classifier()
    category, confidence = classifier.predict(text)
    top_n = classifier.predict_top_n(text, n=3)
    
    return {
        "text": text,
        "predicted_category": category,
        "confidence": confidence,
        "top_3": [{"category": c, "confidence": conf} for c, conf in top_n],
        "model_trained": classifier.is_trained,
    }


@router.post("/predict/execution")
def predict_execution(
    context: Dict,
    decision_data: Dict,
    db: Session = Depends(get_db),
):
    """
    Predice qué opción elegirá el usuario.
    """
    predictor = get_execution_predictor()
    result = predictor.predict(context, decision_data)
    
    return {
        "predicted_option": result.predicted_option,
        "option_1_prob": result.option_1_prob,
        "option_2_prob": result.option_2_prob,
        "confidence": result.confidence,
        "model_trained": predictor.is_trained,
    }


@router.post("/estimate/impact")
def estimate_impact(
    context: Dict,
    decision_data: Dict,
    db: Session = Depends(get_db),
):
    """
    Estima el impacto de una decisión.
    """
    estimator = get_impact_estimator()
    result = estimator.estimate(context, decision_data)
    
    return {
        "cash_delta_estimate": result.cash_delta_estimate,
        "sales_delta_estimate": result.sales_delta_estimate,
        "confidence": result.confidence,
        "method": result.method,
        "model_trained": estimator.is_trained,
    }
