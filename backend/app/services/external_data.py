"""
Servicio de datos externos: Inflación, Dólar, Tasas.
Obtiene datos de APIs públicas argentinas y los cachea.
Usa urllib.request (módulo estándar) para evitar dependencias externas.
"""

from datetime import datetime, timedelta
from typing import Any, Dict, Optional
import urllib.request
import json
import ssl

# Cache simple en memoria
_cache: Dict[str, Dict[str, Any]] = {}
CACHE_TTL_MINUTES = 60  # Cachear por 1 hora
REQUEST_TIMEOUT = 10  # Segundos

# Crear contexto SSL que no verifica certificados (para APIs públicas)
_ssl_context = ssl.create_default_context()
_ssl_context.check_hostname = False
_ssl_context.verify_mode = ssl.CERT_NONE


def _fetch_json(url: str) -> Optional[Any]:
    """Hace una petición GET y retorna el JSON parseado, o None si falla."""
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=REQUEST_TIMEOUT, context=_ssl_context) as response:
            return json.loads(response.read().decode("utf-8"))
    except Exception:
        return None


def _is_cache_valid(key: str) -> bool:
    """Verifica si el cache es válido."""
    if key not in _cache:
        return False
    cached = _cache[key]
    if "timestamp" not in cached:
        return False
    age = datetime.now() - cached["timestamp"]
    return age < timedelta(minutes=CACHE_TTL_MINUTES)


def _get_cached(key: str) -> Optional[Dict[str, Any]]:
    """Obtiene valor del cache si es válido."""
    if _is_cache_valid(key):
        return _cache[key].get("data")
    return None


def _set_cache(key: str, data: Dict[str, Any]) -> None:
    """Guarda valor en cache."""
    _cache[key] = {
        "data": data,
        "timestamp": datetime.now()
    }


# === INFLACIÓN ===

def get_inflation_sync() -> Dict[str, Any]:
    """
    Obtiene datos de inflación desde API pública.
    """
    cached = _get_cached("inflation")
    if cached:
        return cached
    
    data = _fetch_json("https://api.argentinadatos.com/v1/finanzas/indices/inflacion")
    if data and len(data) > 0:
        latest = data[-1] if isinstance(data, list) else data
        result = {
            "monthly_rate": latest.get("valor", 4.5),
            "source": "API Argentina Datos",
            "date": latest.get("fecha", datetime.now().strftime("%Y-%m")),
            "available": True
        }
        _set_cache("inflation", result)
        return result
    
    # Fallback: valores estimados
    result = {
        "monthly_rate": 3.5,
        "annual_rate": 50.0,
        "source": "Estimación local",
        "date": datetime.now().strftime("%Y-%m"),
        "available": True,
        "note": "Valor estimado. Para datos exactos, consultar INDEC."
    }
    _set_cache("inflation", result)
    return result


# === DÓLAR ===

def get_dollar_sync() -> Dict[str, Any]:
    """
    Obtiene cotizaciones del dólar desde API pública.
    """
    cached = _get_cached("dollar")
    if cached:
        return cached
    
    data = _fetch_json("https://dolarapi.com/v1/dolares")
    if data and len(data) > 0:
        oficial = next((d for d in data if d.get("casa") == "oficial"), None)
        blue = next((d for d in data if d.get("casa") == "blue"), None)
        
        result = {
            "oficial": {
                "compra": oficial.get("compra") if oficial else None,
                "venta": oficial.get("venta") if oficial else None,
            } if oficial else None,
            "blue": {
                "compra": blue.get("compra") if blue else None,
                "venta": blue.get("venta") if blue else None,
            } if blue else None,
            "source": "DolarAPI",
            "date": datetime.now().strftime("%Y-%m-%d"),
            "available": True
        }
        _set_cache("dollar", result)
        return result
    
    # Fallback: valores estimados
    result = {
        "oficial": {"compra": 1050, "venta": 1100},
        "blue": {"compra": 1200, "venta": 1250},
        "source": "Estimación local",
        "date": datetime.now().strftime("%Y-%m-%d"),
        "available": True,
        "note": "Valor estimado. Consultar fuente oficial."
    }
    _set_cache("dollar", result)
    return result


# === TASA DE INTERÉS ===

def get_rates_sync() -> Dict[str, Any]:
    """
    Obtiene tasas de interés de referencia.
    """
    cached = _get_cached("rates")
    if cached:
        return cached
    
    data = _fetch_json("https://api.argentinadatos.com/v1/finanzas/tasas/plazoFijo")
    if data and len(data) > 0:
        latest = data[-1] if isinstance(data, list) else data
        result = {
            "plazo_fijo_anual": latest.get("valor"),
            "source": "API Argentina Datos",
            "date": latest.get("fecha", datetime.now().strftime("%Y-%m-%d")),
            "available": True
        }
        _set_cache("rates", result)
        return result
    
    # Fallback
    result = {
        "plazo_fijo_anual": 75.0,
        "source": "Estimación local",
        "date": datetime.now().strftime("%Y-%m-%d"),
        "available": True,
        "note": "Valor estimado. Consultar BCRA."
    }
    _set_cache("rates", result)
    return result


# === CONTEXTO ECONÓMICO COMPLETO ===

def get_economic_context() -> Dict[str, Any]:
    """
    Obtiene contexto económico completo para el motor de decisiones.
    """
    inflation = get_inflation_sync()
    dollar = get_dollar_sync()
    rates = get_rates_sync()
    
    return {
        "inflation": inflation,
        "dollar": dollar,
        "rates": rates,
        "timestamp": datetime.now().isoformat(),
        "summary": {
            "inflation_monthly": inflation.get("monthly_rate"),
            "dollar_blue_venta": dollar.get("blue", {}).get("venta") if dollar.get("blue") else None,
            "plazo_fijo_tna": rates.get("plazo_fijo_anual"),
        }
    }


def enrich_context_with_external_data(context: Dict[str, Any]) -> Dict[str, Any]:
    """
    Enriquece el contexto del negocio con datos económicos externos.
    """
    econ = get_economic_context()
    
    # Agregar datos al contexto
    context["economic"] = econ
    context["inflation_monthly"] = econ["summary"]["inflation_monthly"]
    context["dollar_blue"] = econ["summary"]["dollar_blue_venta"]
    context["plazo_fijo_tna"] = econ["summary"]["plazo_fijo_tna"]
    
    return context


# === CLEAR CACHE ===

def clear_cache() -> None:
    """Limpia el cache de datos externos."""
    global _cache
    _cache = {}
