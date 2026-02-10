"""
ETL Stage 4: Validation
Valida datos antes de upsert, marca errores.
"""
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session

from app.modelo import StagingData, Attachment
from app.etl.ingestion import update_stage


# Reglas de validación por tipo de dato
VALIDATION_RULES = {
    "sale": {
        "required": ["producto", "product", "item", "monto", "amount", "total", "precio", "price"],
        "numeric": ["monto", "amount", "total", "precio", "price", "cantidad", "quantity", "qty"],
        "date": ["fecha", "date"],
        "positive": ["monto", "amount", "total", "precio", "price", "cantidad", "quantity"],
    },
    "expense": {
        "required": ["descripcion", "description", "concepto", "monto", "amount", "total"],
        "numeric": ["monto", "amount", "total", "importe"],
        "date": ["fecha", "date"],
        "positive": ["monto", "amount", "total"],
    },
    "product": {
        "required": ["nombre", "name", "producto", "product"],
        "numeric": ["precio", "price", "costo", "cost", "stock"],
        "positive": ["precio", "price", "stock"],
    },
    "cash_entry": {
        "required": ["monto", "amount", "efectivo", "cash"],
        "numeric": ["monto", "amount", "efectivo", "cash", "total"],
    },
}


def validate_required(data: Dict[str, Any], fields: List[str]) -> List[str]:
    """Valida que al menos uno de los campos requeridos esté presente."""
    errors = []
    
    # Verificar que al menos un campo del grupo esté presente
    found = False
    for field in fields:
        if field in data and data[field] is not None:
            found = True
            break
    
    if not found:
        errors.append(f"Falta campo requerido: uno de {fields}")
    
    return errors


def validate_numeric(data: Dict[str, Any], fields: List[str]) -> List[str]:
    """Valida que los campos numéricos sean válidos."""
    errors = []
    
    for field in fields:
        if field in data and data[field] is not None:
            value = data[field]
            if not isinstance(value, (int, float)):
                errors.append(f"Campo '{field}' debe ser numérico, tiene: {type(value).__name__}")
    
    return errors


def validate_positive(data: Dict[str, Any], fields: List[str]) -> List[str]:
    """Valida que los campos sean positivos."""
    errors = []
    
    for field in fields:
        if field in data and data[field] is not None:
            value = data[field]
            if isinstance(value, (int, float)) and value < 0:
                errors.append(f"Campo '{field}' debe ser positivo, tiene: {value}")
    
    return errors


def validate_date(data: Dict[str, Any], fields: List[str]) -> List[str]:
    """Valida que los campos de fecha sean válidos."""
    errors = []
    
    for field in fields:
        if field in data and data[field] is not None:
            value = data[field]
            # Después de normalización, debería ser string ISO
            if isinstance(value, str):
                try:
                    from datetime import datetime
                    datetime.fromisoformat(value)
                except ValueError:
                    errors.append(f"Campo '{field}' no es fecha válida: {value}")
    
    return errors


def validate_staging_data(
    db: Session,
    staging: StagingData,
) -> StagingData:
    """
    Valida un registro de StagingData.
    """
    errors = []
    
    data = staging.normalized_data or staging.raw_data
    rules = VALIDATION_RULES.get(staging.data_type, {})
    
    # Aplicar reglas
    if "required" in rules:
        errors.extend(validate_required(data, rules["required"]))
    
    if "numeric" in rules:
        errors.extend(validate_numeric(data, rules["numeric"]))
    
    if "positive" in rules:
        errors.extend(validate_positive(data, rules["positive"]))
    
    if "date" in rules:
        errors.extend(validate_date(data, rules["date"]))
    
    # Actualizar staging
    staging.validation_errors = errors if errors else None
    staging.is_valid = len(errors) == 0
    staging.status = "validated" if staging.is_valid else "failed"
    
    db.commit()
    
    return staging


def validate_batch(db: Session, attachment_id: str) -> Dict[str, int]:
    """
    Valida todos los staging records de un attachment.
    """
    update_stage(db, attachment_id, "validation")
    
    records = db.query(StagingData).filter(
        StagingData.attachment_id == attachment_id,
        StagingData.status == "pending",
    ).all()
    
    valid_count = 0
    invalid_count = 0
    
    for record in records:
        validate_staging_data(db, record)
        if record.is_valid:
            valid_count += 1
        else:
            invalid_count += 1
    
    # Calcular quality score del attachment
    total = valid_count + invalid_count
    if total > 0:
        attachment = db.query(Attachment).filter(
            Attachment.id == attachment_id
        ).first()
        if attachment:
            attachment.quality_score = valid_count / total
            db.commit()
    
    return {
        "valid": valid_count,
        "invalid": invalid_count,
        "quality_score": valid_count / total if total > 0 else 0,
    }


def get_validation_errors(db: Session, attachment_id: str) -> List[Dict]:
    """
    Obtiene todos los errores de validación de un attachment.
    """
    records = db.query(StagingData).filter(
        StagingData.attachment_id == attachment_id,
        StagingData.is_valid == False,
    ).all()
    
    errors = []
    for record in records:
        errors.append({
            "staging_id": record.id,
            "data_type": record.data_type,
            "raw_data": record.raw_data,
            "errors": record.validation_errors,
        })
    
    return errors
