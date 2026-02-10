"""
Structured Logging.
Logs con business_id, integration_id, event_id para trazabilidad completa.
"""
import logging
import json
from datetime import datetime
from typing import Optional, Dict, Any
from functools import wraps
import time


class StructuredFormatter(logging.Formatter):
    """Formatter JSON para logs estructurados."""
    
    def format(self, record):
        log_data = {
            "timestamp": datetime.utcnow().isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        
        # Agregar campos extra si existen
        for field in ["business_id", "integration_id", "event_id", 
                       "task_id", "attachment_id", "source", "stage",
                       "duration_ms", "error"]:
            if hasattr(record, field):
                log_data[field] = getattr(record, field)
        
        # Exception info
        if record.exc_info and record.exc_info[0]:
            log_data["exception"] = self.formatException(record.exc_info)
        
        return json.dumps(log_data, ensure_ascii=False)


def setup_structured_logging(level: str = "INFO"):
    """Configura logging estructurado para toda la app."""
    handler = logging.StreamHandler()
    handler.setFormatter(StructuredFormatter())
    
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, level))
    root_logger.addHandler(handler)


def get_logger(name: str) -> logging.Logger:
    """Obtiene logger con nombre."""
    return logging.getLogger(name)


class AutomationLogger:
    """
    Logger contextual para automatizaciones.
    Incluye business_id, event_id en todos los logs.
    """
    
    def __init__(
        self,
        name: str,
        business_id: str,
        event_id: Optional[str] = None,
        integration_id: Optional[str] = None,
    ):
        self.logger = logging.getLogger(name)
        self.context = {
            "business_id": business_id,
            "event_id": event_id,
            "integration_id": integration_id,
        }
    
    def _log(self, level: str, message: str, **kwargs):
        extra = {**self.context, **kwargs}
        getattr(self.logger, level)(message, extra=extra)
    
    def info(self, message: str, **kwargs):
        self._log("info", message, **kwargs)
    
    def warning(self, message: str, **kwargs):
        self._log("warning", message, **kwargs)
    
    def error(self, message: str, **kwargs):
        self._log("error", message, **kwargs)
    
    def stage(self, stage_name: str, message: str, **kwargs):
        """Log con stage del pipeline."""
        self._log("info", message, stage=stage_name, **kwargs)


# Rate limiter simple por business_id
_rate_limits: Dict[str, list] = {}

def check_rate_limit(
    business_id: str,
    max_requests: int = 100,
    window_seconds: int = 3600,
) -> bool:
    """
    Verifica rate limit por business_id.
    Returns True si está dentro del límite.
    """
    now = time.time()
    key = business_id
    
    if key not in _rate_limits:
        _rate_limits[key] = []
    
    # Limpiar requests viejos
    _rate_limits[key] = [
        t for t in _rate_limits[key] 
        if t > now - window_seconds
    ]
    
    if len(_rate_limits[key]) >= max_requests:
        return False
    
    _rate_limits[key].append(now)
    return True


def timed(func):
    """Decorator para medir duración de funciones."""
    @wraps(func)
    def wrapper(*args, **kwargs):
        start = time.time()
        result = func(*args, **kwargs)
        duration_ms = int((time.time() - start) * 1000)
        
        logger = logging.getLogger(func.__module__)
        logger.info(
            f"{func.__name__} completed",
            extra={"duration_ms": duration_ms}
        )
        return result
    return wrapper
