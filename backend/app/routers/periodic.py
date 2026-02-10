"""
Router para análisis periódico (semanal/mensual) y recordatorios.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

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


@router.get("/analysis/weekly/{business_id}")
def weekly_analysis(business_id: str, db: Session = Depends(get_db)):
    """Genera o recupera análisis semanal (últimos 7 días)."""
    try:
        return generate_weekly_analysis(db, business_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generando análisis semanal: {str(e)}")


@router.get("/analysis/monthly/{business_id}")
def monthly_analysis(business_id: str, db: Session = Depends(get_db)):
    """Genera o recupera análisis mensual (últimas 4 semanas)."""
    try:
        return generate_monthly_analysis(db, business_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generando análisis mensual: {str(e)}")


@router.get("/reminders/{business_id}")
def list_reminders(business_id: str, db: Session = Depends(get_db)):
    """
    Obtiene recordatorios pendientes.
    También crea los próximos si no existen.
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
    Devuelve el estado de las decisiones periódicas.
    - weekly_available: Si se puede iniciar una nueva decisión semanal.
    - monthly_available: Si se puede iniciar una nueva decisión mensual (requiere 4 semanales).
    - weekly_count: Cantidad de decisiones semanales acumuladas para el mes.
    """
    # Lógica simplificada: Weekly disponible si no hay decisión en los últimos 7 días
    # Monthly disponible si hay 4 decisiones semanales desde la última mensual
    from app import models
    from app import crud
    from datetime import datetime, timedelta
    
    # Check last weekly decision
    last_weekly = (
        db.query(models.Conversation)
        .filter(
            models.Conversation.business_id == business_id,
            models.Conversation.type == "weekly"
        )
        .order_by(models.Conversation.created_at.desc())
        .first()
    )
    
    weekly_available = True
    if last_weekly:
        # Si fue hace menos de 5 días, no disponible (permitimos un poco de flexibilidad)
        days_since = (datetime.utcnow() - last_weekly.created_at).days
        if days_since < 5:
            weekly_available = False

    # Check monthly availability
    last_monthly = (
        db.query(models.Conversation)
        .filter(
            models.Conversation.business_id == business_id,
            models.Conversation.type == "monthly"
        )
        .order_by(models.Conversation.created_at.desc())
        .first()
    )
    
    # Count weekly decisions since last monthly
    query = db.query(models.Conversation).filter(
        models.Conversation.business_id == business_id,
        models.Conversation.type == "weekly"
    )
    
    if last_monthly:
        query = query.filter(models.Conversation.created_at > last_monthly.created_at)
        
    weekly_count = query.count()
    monthly_available = weekly_count >= 4
    
    return {
        "weekly_available": weekly_available,
        "monthly_available": monthly_available,
        "weekly_count": weekly_count,
        "next_weekly_date": (last_weekly.created_at + timedelta(days=7)).isoformat() if last_weekly else None
    }


@router.post("/weekly/start")
def start_weekly(payload: dict, db: Session = Depends(get_db)):
    """Inicia una conversación de Decisión Semanal."""
    business_id = payload.get("business_id")
    if not business_id:
        raise HTTPException(status_code=400, detail="business_id required")
        
    from app import crud
    from datetime import date
    
    today = date.today().isoformat()
    title = f"Decisión Semanal - {today}"
    
    # Crear conversación
    conversation = crud.create_conversation(
        db, 
        business_id, 
        title=title, 
        type="weekly",
        meta={"week_start": today}
    )
    
    # Mensaje inicial del sistema/backend
    initial_msg = (
        "Hola. Vamos a analizar los datos de esta semana para tomar una decisión estratégica. "
        "Estoy revisando tus métricas... ¿Hay algo específico que haya pasado esta semana que deba saber?"
    )
    
    crud.create_message(
        db, 
        business_id, 
        "web", 
        "assistant", 
        initial_msg, 
        conversation_id=conversation.id
    )
    
    return {"conversation_id": conversation.id, "initial_message": initial_msg}


@router.post("/monthly/start")
def start_monthly(payload: dict, db: Session = Depends(get_db)):
    """Inicia una conversación de Decisión Mensual."""
    business_id = payload.get("business_id")
    if not business_id:
        raise HTTPException(status_code=400, detail="business_id required")
        
    from app import crud
    from datetime import date
    
    today = date.today().isoformat()
    title = f"Decisión Mensual - {today}"
    
    # Crear conversación
    conversation = crud.create_conversation(
        db, 
        business_id, 
        title=title, 
        type="monthly",
        meta={"month_start": today}
    )
    
    # Mensaje inicial
    initial_msg = (
        "Hola. Ha pasado un mes de operativa. Vamos a revisar la tendencia de las últimas 4 semanas "
        "y definir el rumbo para el próximo mes. ¿Estás listo?"
    )
    
    crud.create_message(
        db, 
        business_id, 
        "web", 
        "assistant", 
        initial_msg, 
        conversation_id=conversation.id
    )
    
    return {"conversation_id": conversation.id, "initial_message": initial_msg}
