from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app import crud, schemas
from app.database import get_db

router = APIRouter(prefix="/decisions", tags=["decisions"])


@router.post("", response_model=schemas.DecisionOut)
def create_decision(payload: schemas.DecisionCreate, db: Session = Depends(get_db)):
    return crud.create_decision(
        db,
        payload.business_id,
        payload.week_start,
        payload.decision_code,
        payload.decision_type,
        payload.priority_level,
        payload.impact_level,
        payload.rule,
        payload.diagnosis,
        payload.risk_if_no_action,
        payload.expected_benefit,
        payload.option_1,
        payload.option_2,
        payload.do_not_do,
        payload.blocked_by,
        payload.blocks_lower_until,
    )


@router.post("/{decision_id}/authorize", response_model=schemas.AuthorizationOut)
def authorize_decision(decision_id: str, payload: schemas.AuthorizationCreate, db: Session = Depends(get_db)):
    return crud.authorize_decision(db, decision_id, payload.user_id, payload.chosen_option, payload.confirmed)