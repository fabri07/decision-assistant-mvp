"""
ETL Stage 1: Classification
Clasifica el tipo de documento (ventas, gastos, stock, etc).
"""
import re
from typing import Optional, Tuple, Dict
from pathlib import Path
from sqlalchemy.orm import Session

from app.models import Attachment
from app.etl.ingestion import update_stage


# Patrones para clasificación por nombre de archivo
FILENAME_PATTERNS = {
    "ventas": [
        r"venta", r"sale", r"factura.*venta", r"ticket", r"recibo",
    ],
    "gastos": [
        r"gasto", r"expense", r"factura.*compra", r"proveedor", r"pago",
    ],
    "stock": [
        r"stock", r"inventario", r"inventory", r"producto", r"mercader",
    ],
    "nomina": [
        r"sueldo", r"salary", r"nomina", r"payroll", r"empleado",
    ],
    "caja": [
        r"caja", r"cash", r"arqueo", r"cierre.*caja",
    ],
    "factura": [
        r"factura", r"invoice", r"comprobante",
    ],
}

# MIME types esperados
EXPECTED_MIME_TYPES = {
    "spreadsheet": [
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "application/vnd.ms-excel",
        "text/csv",
    ],
    "pdf": ["application/pdf"],
    "image": ["image/png", "image/jpeg"],
    "text": ["text/plain"],
}


def classify_by_filename(filename: str) -> Tuple[Optional[str], float]:
    """
    Clasifica documento por patrones en el nombre.
    
    Returns:
        Tupla (doc_type, confidence)
    """
    filename_lower = filename.lower()
    
    for doc_type, patterns in FILENAME_PATTERNS.items():
        for pattern in patterns:
            if re.search(pattern, filename_lower):
                return doc_type, 0.8
    
    return None, 0.0


def classify_by_mime(mime_type: str) -> str:
    """
    Determina familia de documento por MIME type.
    """
    for family, mimes in EXPECTED_MIME_TYPES.items():
        if mime_type in mimes:
            return family
    return "unknown"


def classify_document(
    db: Session,
    attachment: Attachment,
) -> Tuple[Optional[str], float]:
    """
    Clasifica el tipo de documento.
    
    Estrategia:
    1. Clasificar por nombre de archivo (alta confianza)
    2. Si no, inferir por tipo de contenido
    
    Returns:
        Tupla (doc_type, confidence)
    """
    update_stage(db, attachment.id, "classification")
    
    # 1. Por nombre de archivo
    doc_type, confidence = classify_by_filename(attachment.original_filename)
    
    if doc_type:
        attachment.doc_type = doc_type
        attachment.doc_type_confidence = confidence
        db.commit()
        return doc_type, confidence
    
    # 2. Por familia de archivo (menor confianza)
    family = classify_by_mime(attachment.mime_type or "")
    
    # Heurística: spreadsheets sin nombre claro → ventas
    if family == "spreadsheet":
        doc_type = "ventas"
        confidence = 0.5
    elif family == "pdf":
        doc_type = "factura"
        confidence = 0.5
    elif family == "image":
        doc_type = "ticket"
        confidence = 0.4
    else:
        doc_type = None
        confidence = 0.0
    
    if doc_type:
        attachment.doc_type = doc_type
        attachment.doc_type_confidence = confidence
        db.commit()
    
    return doc_type, confidence


def get_unclassified(db: Session, limit: int = 10) -> list:
    """Obtiene attachments sin clasificar."""
    return db.query(Attachment).filter(
        Attachment.status.in_(["pending", "processing"]),
        Attachment.doc_type.is_(None),
    ).limit(limit).all()
