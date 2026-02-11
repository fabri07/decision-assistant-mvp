"""
Idempotency Layer.
Previene reprocesamiento de archivos/eventos duplicados.
"""
import hashlib
from datetime import datetime, timedelta
from typing import Optional, Tuple
from sqlalchemy.orm import Session

from app.models import IdempotencyKey


def compute_idempotency_key(
    content: bytes,
    source: str,
    source_id: Optional[str] = None,
) -> str:
    """
    Genera key única para un evento.
    
    Args:
        content: Contenido del archivo/mensaje
        source: Origen (gmail, whatsapp, drive, upload)
        source_id: ID externo opcional (message_id, file_id)
    """
    hasher = hashlib.sha256()
    hasher.update(content)
    hasher.update(source.encode())
    if source_id:
        hasher.update(source_id.encode())
    return hasher.hexdigest()[:32]


def check_idempotency(
    db: Session,
    key: str,
    ttl_hours: int = 24,
) -> Tuple[bool, Optional[str]]:
    """
    Verifica si un evento ya fue procesado.
    
    Returns:
        (is_duplicate, existing_task_id)
    """
    existing = db.query(IdempotencyKey).filter(
        IdempotencyKey.key == key
    ).first()
    
    if existing:
        # Verificar TTL
        if existing.created_at > datetime.utcnow() - timedelta(hours=ttl_hours):
            return True, existing.task_id
        else:
            # Expirado, eliminar y permitir
            db.delete(existing)
            db.commit()
            return False, None
    
    return False, None


def register_idempotency(
    db: Session,
    key: str,
    source: str,
    task_id: str,
    business_id: str,
    metadata: Optional[dict] = None,
) -> IdempotencyKey:
    """
    Registra un evento procesado.
    """
    entry = IdempotencyKey(
        key=key,
        source=source,
        task_id=task_id,
        business_id=business_id,
        meta_data=metadata,
    )
    db.add(entry)
    db.commit()
    return entry


def cleanup_expired(db: Session, hours: int = 48) -> int:
    """
    Limpia keys expiradas.
    """
    cutoff = datetime.utcnow() - timedelta(hours=hours)
    deleted = db.query(IdempotencyKey).filter(
        IdempotencyKey.created_at < cutoff
    ).delete()
    db.commit()
    return deleted
