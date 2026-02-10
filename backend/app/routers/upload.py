"""
API Router para upload de archivos.
Endpoints para subir, procesar y revisar archivos.
"""
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, BackgroundTasks
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, List

from app.database import get_db
from app.etl.ingestion import ingest_file
from app.etl.pipeline import process_attachment, get_pipeline_status
from app.etl.validation import get_validation_errors
from app.models import Attachment, StagingData

router = APIRouter(prefix="/upload", tags=["upload"])


# Schemas
class UploadResponse(BaseModel):
    success: bool
    attachment_id: Optional[str] = None
    filename: Optional[str] = None
    message: Optional[str] = None


class PipelineStatusResponse(BaseModel):
    attachment_id: str
    filename: str
    status: str
    current_stage: Optional[str]
    doc_type: Optional[str]
    quality_score: Optional[float]
    error: Optional[str]
    staging: dict


class StagingReviewRequest(BaseModel):
    corrections: dict  # {field: new_value}


# Endpoints

@router.post("/file", response_model=UploadResponse)
async def upload_file(
    file: UploadFile = File(...),
    business_id: str = None,
    user_id: str = None,
    background_tasks: BackgroundTasks = None,
    db: Session = Depends(get_db),
):
    """
    Sube un archivo y lo procesa automáticamente.
    
    Tipos soportados:
    - Estructurados: Excel (.xlsx, .xls), CSV (.csv), JSON, XML
    - Semi-estructurados: PDF (.pdf)
    - No estructurados: Imágenes (.jpg, .png), Audio (.mp3, .ogg), Texto, WhatsApp exports
    """
    if not business_id or not user_id:
        raise HTTPException(status_code=400, detail="business_id y user_id son requeridos")
    
    # Validar extensión
    allowed_extensions = [
        # Estructurados
        ".xlsx", ".xls", ".csv", ".json", ".xml",
        # PDF
        ".pdf",
        # Imágenes
        ".jpg", ".jpeg", ".png", ".bmp", ".tiff", ".webp",
        # Audio
        ".mp3", ".wav", ".ogg", ".m4a", ".opus", ".webm",
        # Texto
        ".txt",
    ]
    ext = "." + file.filename.split(".")[-1].lower() if "." in file.filename else ""
    
    if ext not in allowed_extensions:
        raise HTTPException(
            status_code=400,
            detail=f"Tipo de archivo no soportado. Permitidos: {', '.join(allowed_extensions)}"
        )
    
    # Leer contenido
    file_data = await file.read()
    
    # Validar tamaño (max 10MB)
    if len(file_data) > 10 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="Archivo muy grande (máximo 10MB)")
    
    # Ingestar archivo
    attachment = ingest_file(
        db=db,
        file_data=file_data,
        original_filename=file.filename,
        business_id=business_id,
        user_id=user_id,
    )
    
    # Procesar en background
    if background_tasks:
        background_tasks.add_task(process_attachment, db, attachment.id)
    
    return UploadResponse(
        success=True,
        attachment_id=attachment.id,
        filename=file.filename,
        message="Archivo cargado. Procesando...",
    )


@router.get("/status/{attachment_id}", response_model=PipelineStatusResponse)
def get_status(
    attachment_id: str,
    db: Session = Depends(get_db),
):
    """
    Obtiene el estado del pipeline para un archivo.
    """
    status = get_pipeline_status(db, attachment_id)
    
    if "error" in status and status["error"] == "Attachment not found":
        raise HTTPException(status_code=404, detail="Archivo no encontrado")
    
    return status


@router.post("/process/{attachment_id}")
def process_file(
    attachment_id: str,
    db: Session = Depends(get_db),
):
    """
    Procesa manualmente un archivo (si no se procesó automáticamente).
    """
    result = process_attachment(db, attachment_id)
    return result


@router.get("/errors/{attachment_id}")
def get_errors(
    attachment_id: str,
    db: Session = Depends(get_db),
):
    """
    Obtiene los errores de validación de un archivo.
    Útil para mostrar al usuario qué corregir.
    """
    errors = get_validation_errors(db, attachment_id)
    return {
        "attachment_id": attachment_id,
        "error_count": len(errors),
        "errors": errors,
    }


@router.get("/staging/{attachment_id}")
def get_staging_data(
    attachment_id: str,
    status: Optional[str] = None,
    limit: int = 100,
    db: Session = Depends(get_db),
):
    """
    Obtiene los datos de staging de un archivo.
    """
    query = db.query(StagingData).filter(
        StagingData.attachment_id == attachment_id
    )
    
    if status:
        query = query.filter(StagingData.status == status)
    
    records = query.limit(limit).all()
    
    return {
        "attachment_id": attachment_id,
        "count": len(records),
        "records": [
            {
                "id": r.id,
                "data_type": r.data_type,
                "status": r.status,
                "is_valid": r.is_valid,
                "raw_data": r.raw_data,
                "normalized_data": r.normalized_data,
                "validation_errors": r.validation_errors,
            }
            for r in records
        ],
    }


@router.put("/staging/{staging_id}/review")
def review_staging(
    staging_id: str,
    request: StagingReviewRequest,
    user_id: str,
    db: Session = Depends(get_db),
):
    """
    Permite al usuario corregir datos de staging.
    """
    staging = db.query(StagingData).filter(StagingData.id == staging_id).first()
    
    if not staging:
        raise HTTPException(status_code=404, detail="Registro no encontrado")
    
    # Aplicar correcciones
    if staging.normalized_data:
        staging.normalized_data.update(request.corrections)
    else:
        staging.normalized_data = request.corrections
    
    staging.human_reviewed = True
    staging.human_corrections = request.corrections
    staging.reviewed_by = user_id
    
    from datetime import datetime
    staging.reviewed_at = datetime.utcnow()
    staging.status = "reviewed"
    staging.is_valid = True  # Marcar como válido después de corrección
    
    db.commit()
    
    return {
        "success": True,
        "staging_id": staging_id,
        "status": "reviewed",
    }


@router.get("/list/{business_id}")
def list_attachments(
    business_id: str,
    status: Optional[str] = None,
    limit: int = 50,
    db: Session = Depends(get_db),
):
    """
    Lista archivos subidos por un negocio.
    """
    query = db.query(Attachment).filter(
        Attachment.business_id == business_id
    )
    
    if status:
        query = query.filter(Attachment.status == status)
    
    attachments = query.order_by(Attachment.uploaded_at.desc()).limit(limit).all()
    
    return {
        "business_id": business_id,
        "count": len(attachments),
        "attachments": [
            {
                "id": a.id,
                "filename": a.original_filename,
                "doc_type": a.doc_type,
                "status": a.status,
                "quality_score": float(a.quality_score) if a.quality_score else None,
                "uploaded_at": a.uploaded_at.isoformat() if a.uploaded_at else None,
            }
            for a in attachments
        ],
    }
