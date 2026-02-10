"""
ETL Stage 0: Ingestion
Recibe archivos y los almacena para procesamiento.
"""
import os
import shutil
import hashlib
from datetime import datetime
from typing import Optional, Tuple
from pathlib import Path
from sqlalchemy.orm import Session

from app.models import Attachment

# Directorio base para archivos
UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", "uploads"))
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


def compute_file_hash(file_path: Path) -> str:
    """Calcula hash SHA256 del archivo."""
    sha256_hash = hashlib.sha256()
    with open(file_path, "rb") as f:
        for byte_block in iter(lambda: f.read(4096), b""):
            sha256_hash.update(byte_block)
    return sha256_hash.hexdigest()


def get_mime_type(filename: str) -> str:
    """Determina MIME type por extensión."""
    ext = Path(filename).suffix.lower()
    mime_map = {
        ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        ".xls": "application/vnd.ms-excel",
        ".csv": "text/csv",
        ".pdf": "application/pdf",
        ".png": "image/png",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".txt": "text/plain",
    }
    return mime_map.get(ext, "application/octet-stream")


def ingest_file(
    db: Session,
    file_data: bytes,
    original_filename: str,
    business_id: str,
    user_id: str,
) -> Attachment:
    """
    Ingesta un archivo y crea registro Attachment.
    
    Args:
        db: Sesión de base de datos
        file_data: Bytes del archivo
        original_filename: Nombre original
        business_id: ID del negocio
        user_id: ID del usuario
        
    Returns:
        Attachment creado
    """
    # Crear directorio para el negocio
    business_dir = UPLOAD_DIR / business_id
    business_dir.mkdir(parents=True, exist_ok=True)
    
    # Generar nombre único
    timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    ext = Path(original_filename).suffix
    safe_name = f"{timestamp}_{hashlib.md5(original_filename.encode()).hexdigest()[:8]}{ext}"
    
    storage_path = business_dir / safe_name
    
    # Guardar archivo
    with open(storage_path, "wb") as f:
        f.write(file_data)
    
    # Crear registro
    attachment = Attachment(
        business_id=business_id,
        user_id=user_id,
        original_filename=original_filename,
        storage_path=str(storage_path),
        mime_type=get_mime_type(original_filename),
        file_size=len(file_data),
        status="pending",
        current_stage="ingestion",
    )
    
    db.add(attachment)
    db.commit()
    db.refresh(attachment)
    
    return attachment


def update_stage(
    db: Session,
    attachment_id: str,
    stage: str,
    status: str = "processing",
    error: Optional[str] = None,
) -> None:
    """Actualiza el stage actual del attachment."""
    attachment = db.query(Attachment).filter(Attachment.id == attachment_id).first()
    if attachment:
        attachment.current_stage = stage
        attachment.status = status
        if error:
            attachment.error_message = error
        if status == "completed":
            attachment.processed_at = datetime.utcnow()
        db.commit()


def get_pending_attachments(db: Session, limit: int = 10) -> list:
    """Obtiene attachments pendientes de procesar."""
    return db.query(Attachment).filter(
        Attachment.status == "pending"
    ).limit(limit).all()
