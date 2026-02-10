"""
Celery Tasks - ETL Processing.
Tareas asíncronas para procesamiento pesado de archivos.
"""
from datetime import datetime
from typing import Optional
import logging

from app.core.celery_app import celery_app

logger = logging.getLogger(__name__)


@celery_app.task(
    name="app.tasks.etl.process_file",
    queue="etl",
    bind=True,
    max_retries=3,
    default_retry_delay=30,
)
def process_file(self, attachment_id: str, business_id: str, event_id: Optional[str] = None):
    """
    Procesa un archivo a través del pipeline ETL completo.
    """
    from app.database import SessionLocal
    from app.etl.pipeline import process_attachment
    from app.modelo import TaskJob, AutomationEvent
    
    db = SessionLocal()
    
    try:
        # Actualizar TaskJob
        job = db.query(TaskJob).filter(
            TaskJob.celery_task_id == self.request.id
        ).first()
        if job:
            job.status = "running"
            job.started_at = datetime.utcnow()
            db.commit()
        
        # Ejecutar pipeline
        result = process_attachment(db, attachment_id)
        
        # Actualizar TaskJob
        if job:
            job.status = "completed" if result.get("success") else "failed"
            job.result = result
            job.completed_at = datetime.utcnow()
            job.duration_ms = int((datetime.utcnow() - job.started_at).total_seconds() * 1000) if job.started_at else None
            db.commit()
        
        # Actualizar AutomationEvent
        if event_id:
            event = db.query(AutomationEvent).filter(
                AutomationEvent.id == event_id
            ).first()
            if event:
                event.status = "completed" if result.get("success") else "failed"
                event.result = result
                event.completed_at = datetime.utcnow()
                event.duration_ms = int((datetime.utcnow() - event.received_at).total_seconds() * 1000)
                db.commit()
        
        return result
        
    except Exception as e:
        logger.error(f"ETL task failed: {e}", extra={"business_id": business_id, "attachment_id": attachment_id})
        
        if job:
            job.status = "failed"
            job.error = str(e)
            job.retries = self.request.retries
            db.commit()
        
        # Retry
        raise self.retry(exc=e)
    finally:
        db.close()


@celery_app.task(
    name="app.tasks.etl.process_automation",
    queue="etl",
    bind=True,
    max_retries=2,
)
def process_automation(
    self,
    event_id: str,
    business_id: str,
    event_type: str,
    payload: dict,
):
    """
    Procesa un evento de automatización completo:
    1. ETL del archivo/datos
    2. Análisis
    3. Generación de decisiones
    """
    from app.database import SessionLocal
    from app.modelo import AutomationEvent
    
    db = SessionLocal()
    
    try:
        event = db.query(AutomationEvent).filter(
            AutomationEvent.id == event_id
        ).first()
        
        if event:
            event.status = "processing"
            event.started_at = datetime.utcnow()
            db.commit()
        
        # Importar procesador apropiado
        from app.automations import get_processor
        processor = get_processor(event_type)
        
        if processor:
            result = processor.process(db, business_id, payload)
            
            if event:
                event.status = "completed"
                event.result = result
                event.decisions_generated = result.get("decisions", [])
                event.completed_at = datetime.utcnow()
                event.duration_ms = int((datetime.utcnow() - event.started_at).total_seconds() * 1000) if event.started_at else None
                db.commit()
            
            return result
        else:
            error = f"No processor found for event_type: {event_type}"
            if event:
                event.status = "failed"
                event.error = error
                db.commit()
            return {"success": False, "error": error}
            
    except Exception as e:
        logger.error(f"Automation task failed: {e}", extra={"business_id": business_id, "event_id": event_id})
        raise self.retry(exc=e)
    finally:
        db.close()
