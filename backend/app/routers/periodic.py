"""
Router para analisis periodico (semanal/mensual) y recordatorios.
"""
from datetime import date, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app import crud, models
from app.database import get_db
from app.services.periodic_analysis import (
    generate_weekly_analysis,
    generate_monthly_analysis,
    get_pending_reminders,
    ensure_reminders,
    dismiss_reminder,
    act_on_reminder,
)

router = APIRouter(prefix="/periodic", tags=["periodic"])


def _compute_periodic_status(business_id: str, db: Session) -> dict:
    """Estado de activacion temporal de decisiones semanales/mensuales."""
    now = datetime.utcnow()
    week_start = (now - timedelta(days=now.weekday())).replace(
        hour=0, minute=0, second=0, microsecond=0
    )
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    next_week_start = week_start + timedelta(days=7)

    if month_start.month == 12:
        next_month_start = month_start.replace(year=month_start.year + 1, month=1, day=1)
    else:
        next_month_start = month_start.replace(month=month_start.month + 1, day=1)

    last_weekly = (
        db.query(models.Conversation)
        .filter(
            models.Conversation.business_id == business_id,
            models.Conversation.type == "weekly",
        )
        .order_by(models.Conversation.created_at.desc())
        .first()
    )

    last_monthly = (
        db.query(models.Conversation)
        .filter(
            models.Conversation.business_id == business_id,
            models.Conversation.type == "monthly",
        )
        .order_by(models.Conversation.created_at.desc())
        .first()
    )

    weekly_available = not (last_weekly and last_weekly.created_at and last_weekly.created_at >= week_start)
    monthly_available = not (last_monthly and last_monthly.created_at and last_monthly.created_at >= month_start)

    weekly_count = (
        db.query(models.Conversation)
        .filter(
            models.Conversation.business_id == business_id,
            models.Conversation.type == "weekly",
            models.Conversation.created_at >= month_start,
        )
        .count()
    )

    return {
        "weekly_available": weekly_available,
        "monthly_available": monthly_available,
        "weekly_count": weekly_count,
        "next_weekly_date": next_week_start.isoformat(),
        "next_monthly_date": next_month_start.isoformat(),
    }


@router.get("/analysis/weekly/{business_id}")
def weekly_analysis(business_id: str, db: Session = Depends(get_db)):
    """Genera o recupera analisis semanal (ultimos 7 dias)."""
    try:
        return generate_weekly_analysis(db, business_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generando analisis semanal: {str(e)}")


@router.get("/analysis/monthly/{business_id}")
def monthly_analysis(business_id: str, db: Session = Depends(get_db)):
    """Genera o recupera analisis mensual (ultimas 4 semanas)."""
    try:
        return generate_monthly_analysis(db, business_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generando analisis mensual: {str(e)}")


@router.get("/reminders/{business_id}")
def list_reminders(business_id: str, db: Session = Depends(get_db)):
    """
    Obtiene recordatorios pendientes.
    Tambien crea los proximos si no existen.
    """
    ensure_reminders(db, business_id)
    reminders = get_pending_reminders(db, business_id)
    return {"reminders": reminders, "count": len(reminders)}


@router.post("/reminders/{reminder_id}/dismiss")
def dismiss(reminder_id: str, db: Session = Depends(get_db)):
    """Descarta un recordatorio."""
    if dismiss_reminder(db, reminder_id):
        return {"success": True, "mensaje": "Recordatorio descartado"}
    raise HTTPException(status_code=404, detail="Recordatorio no encontrado")


@router.post("/reminders/{reminder_id}/act")
def act(reminder_id: str, db: Session = Depends(get_db)):
    """Marca un recordatorio como actuado."""
    if act_on_reminder(db, reminder_id):
        return {"success": True, "mensaje": "Recordatorio marcado como actuado"}
    raise HTTPException(status_code=404, detail="Recordatorio no encontrado")


@router.get("/status/{business_id}")
def periodic_status(business_id: str, db: Session = Depends(get_db)):
    """
    Devuelve el estado de decisiones periodicas basado en tiempo calendario.
    - weekly_available: maximo una decision semanal por semana calendario.
    - monthly_available: maximo una decision mensual por mes calendario.
    - weekly_count: cantidad de decisiones semanales del mes actual.
    """
    return _compute_periodic_status(business_id, db)


@router.post("/weekly/start")
def start_weekly(payload: dict, db: Session = Depends(get_db)):
    """Inicia una conversacion de Decision Semanal."""
    business_id = payload.get("business_id")
    if not business_id:
        raise HTTPException(status_code=400, detail="business_id required")

    status = _compute_periodic_status(business_id, db)
    if not status["weekly_available"]:
        raise HTTPException(
            status_code=409,
            detail=f"La decision semanal ya fue iniciada esta semana. Proxima fecha: {status['next_weekly_date']}",
        )

    today = date.today().isoformat()
    title = f"Decision Semanal - {today}"

    conversation = crud.create_conversation(
        db,
        business_id,
        title=title,
        type="weekly",
        meta={"week_start": today},
    )

    initial_msg = (
        "Hola. Vamos a analizar los datos de esta semana para tomar una decision estrategica. "
        "Estoy revisando tus metricas... Hay algo especifico que haya pasado esta semana que deba saber?"
    )

    crud.create_message(
        db,
        business_id,
        "web",
        "assistant",
        initial_msg,
        conversation_id=conversation.id,
    )

    return {"conversation_id": conversation.id, "initial_message": initial_msg}


@router.post("/monthly/start")
def start_monthly(payload: dict, db: Session = Depends(get_db)):
    """Inicia una conversacion de Decision Mensual."""
    business_id = payload.get("business_id")
    if not business_id:
        raise HTTPException(status_code=400, detail="business_id required")

    status = _compute_periodic_status(business_id, db)
    if not status["monthly_available"]:
        raise HTTPException(
            status_code=409,
            detail=f"La decision mensual ya fue iniciada este mes. Proxima fecha: {status['next_monthly_date']}",
        )

    today = date.today().isoformat()
    title = f"Decision Mensual - {today}"

    conversation = crud.create_conversation(
        db,
        business_id,
        title=title,
        type="monthly",
        meta={"month_start": today},
    )

    initial_msg = (
        "Hola. Ha pasado un mes de operativa. Vamos a revisar la tendencia de las ultimas 4 semanas "
        "y definir el rumbo para el proximo mes. Estas listo?"
    )

    crud.create_message(
        db,
        business_id,
        "web",
        "assistant",
        initial_msg,
        conversation_id=conversation.id,
    )

    return {"conversation_id": conversation.id, "initial_message": initial_msg}
