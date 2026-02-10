"""
Router para datos económicos externos (inflación, dólar, tasas).
"""

from fastapi import APIRouter
from typing import Dict

from app.services.external_data import (
    get_economic_context,
    get_inflation_sync,
    get_dollar_sync,
    get_rates_sync,
    clear_cache,
)

router = APIRouter(prefix="/economic", tags=["economic"])


@router.get("/all")
def get_all_economic_data() -> Dict:
    """
    Retorna todos los datos económicos disponibles.
    Incluye inflación, dólar y tasas de interés.
    """
    return get_economic_context()


@router.get("/inflation")
def get_inflation() -> Dict:
    """
    Retorna datos de inflación mensual.
    Fuente: APIs públicas argentinas.
    """
    return get_inflation_sync()


@router.get("/dollar")
def get_dollar() -> Dict:
    """
    Retorna cotizaciones del dólar (oficial y blue).
    Fuente: APIs públicas argentinas.
    """
    return get_dollar_sync()


@router.get("/rates")
def get_rates() -> Dict:
    """
    Retorna tasas de interés de referencia.
    Fuente: APIs públicas argentinas.
    """
    return get_rates_sync()


@router.post("/refresh")
def refresh_cache() -> Dict:
    """
    Limpia el cache de datos económicos para forzar actualización.
    """
    clear_cache()
    return {"status": "ok", "message": "Cache limpiado. Próxima consulta traerá datos frescos."}
