"""
ETL Stage 3: Normalization
Normaliza monedas, números, fechas según custom_terms.yml.
"""
import re
from datetime import datetime
from typing import Dict, Any, Optional, List
from sqlalchemy.orm import Session

from app.models import StagingData
from app.etl.ingestion import update_stage


# Términos personalizados para normalización
CUSTOM_TERMS = {
    # Monedas
    "currency": {
        "pesos": "ARS",
        "peso": "ARS",
        "$": "ARS",
        "ars": "ARS",
        "dolares": "USD",
        "dolar": "USD",
        "usd": "USD",
        "us$": "USD",
    },
    # Unidades
    "units": {
        "unid": "unit",
        "unidad": "unit",
        "unidades": "unit",
        "u": "unit",
        "kg": "kg",
        "kilo": "kg",
        "kilos": "kg",
        "lt": "l",
        "litro": "l",
        "litros": "l",
    },
    # Booleanos
    "boolean": {
        "si": True,
        "sí": True,
        "yes": True,
        "verdadero": True,
        "true": True,
        "1": True,
        "no": False,
        "falso": False,
        "false": False,
        "0": False,
    },
}

# Formatos de fecha argentinos
DATE_FORMATS = [
    "%d/%m/%Y",
    "%d-%m-%Y",
    "%Y-%m-%d",
    "%d/%m/%y",
    "%d-%m-%y",
    "%Y/%m/%d",
]


def parse_number(value: Any) -> Optional[float]:
    """
    Parsea número desde formato argentino (1.234,56) o internacional.
    """
    if value is None:
        return None
    
    if isinstance(value, (int, float)):
        return float(value)
    
    s = str(value).strip()
    
    if not s or s in ["-", ""]:
        return None
    
    # Remover símbolos de moneda
    s = re.sub(r"[$€£¥]", "", s).strip()
    
    # Detectar formato
    # Formato argentino: 1.234,56 (punto para miles, coma para decimal)
    # Formato internacional: 1,234.56 (coma para miles, punto para decimal)
    
    has_comma = "," in s
    has_dot = "." in s
    
    if has_comma and has_dot:
        # Determinar cuál es decimal
        if s.rfind(",") > s.rfind("."):
            # Formato argentino: 1.234,56
            s = s.replace(".", "").replace(",", ".")
        else:
            # Formato internacional: 1,234.56
            s = s.replace(",", "")
    elif has_comma:
        # Solo coma, probablemente decimal argentino
        s = s.replace(",", ".")
    
    try:
        return float(s)
    except ValueError:
        return None


def parse_date(value: Any) -> Optional[str]:
    """
    Parsea fecha y retorna ISO format.
    """
    if value is None:
        return None
    
    if isinstance(value, datetime):
        return value.date().isoformat()
    
    s = str(value).strip()
    
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(s, fmt).date().isoformat()
        except ValueError:
            continue
    
    return None


def normalize_currency(value: str) -> str:
    """Normaliza código de moneda."""
    return CUSTOM_TERMS["currency"].get(value.lower(), value.upper())


def normalize_unit(value: str) -> str:
    """Normaliza unidad de medida."""
    return CUSTOM_TERMS["units"].get(value.lower(), value)


def normalize_boolean(value: Any) -> Optional[bool]:
    """Normaliza valor booleano."""
    if isinstance(value, bool):
        return value
    s = str(value).lower().strip()
    return CUSTOM_TERMS["boolean"].get(s)


def normalize_row(raw_data: Dict[str, Any], data_type: str) -> Dict[str, Any]:
    """
    Normaliza una fila de datos.
    """
    normalized = {}
    
    for key, value in raw_data.items():
        # Detectar tipo de campo por nombre
        key_lower = key.lower()
        
        # Campos numéricos
        if any(k in key_lower for k in ["precio", "price", "monto", "amount", "total", "subtotal", "costo", "cost", "importe", "cantidad", "quantity", "qty", "stock"]):
            normalized[key] = parse_number(value)
        
        # Campos de fecha
        elif any(k in key_lower for k in ["fecha", "date", "dia", "day"]):
            normalized[key] = parse_date(value)
        
        # Campos de moneda
        elif any(k in key_lower for k in ["moneda", "currency"]):
            normalized[key] = normalize_currency(str(value) if value else "ARS")
        
        # Campos de unidad
        elif any(k in key_lower for k in ["unidad", "unit"]):
            normalized[key] = normalize_unit(str(value) if value else "unit")
        
        # Campos booleanos
        elif any(k in key_lower for k in ["activo", "active", "visible", "habilitado", "enabled"]):
            normalized[key] = normalize_boolean(value)
        
        # Strings: limpiar espacios
        elif isinstance(value, str):
            normalized[key] = value.strip()
        
        else:
            normalized[key] = value
    
    # Agregar metadata de normalización
    normalized["_normalized_at"] = datetime.utcnow().isoformat()
    
    return normalized


def normalize_staging_data(
    db: Session,
    staging: StagingData,
) -> StagingData:
    """
    Normaliza un registro de StagingData.
    """
    try:
        normalized = normalize_row(staging.raw_data, staging.data_type)
        staging.normalized_data = normalized
        db.commit()
    except Exception as e:
        staging.validation_errors = staging.validation_errors or []
        staging.validation_errors.append(f"Normalization error: {str(e)}")
        db.commit()
    
    return staging


def normalize_batch(db: Session, attachment_id: str) -> int:
    """
    Normaliza todos los staging records de un attachment.
    Returns número de registros normalizados.
    """
    update_stage(db, attachment_id, "normalization")
    
    records = db.query(StagingData).filter(
        StagingData.attachment_id == attachment_id,
        StagingData.normalized_data.is_(None),
    ).all()
    
    count = 0
    for record in records:
        normalize_staging_data(db, record)
        count += 1
    
    return count
