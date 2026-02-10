"""
Router para endpoints relacionados con el catálogo de decisiones.
"""

from fastapi import APIRouter
from typing import Dict, List

from app.services.decision_catalog import (
    DECISION_CATALOG,
    get_decisions_by_category,
    get_decisions_by_priority,
    get_decision_by_code,
)
from app.services.decision_engine import get_decision_summary

router = APIRouter(prefix="/catalog", tags=["catalog"])


@router.get("/stats")
def get_catalog_stats() -> Dict:
    """
    Retorna estadísticas del catálogo de decisiones.
    """
    total = len(DECISION_CATALOG)
    
    by_type = {
        "A": len([d for d in DECISION_CATALOG if d.type == "A"]),
        "B": len([d for d in DECISION_CATALOG if d.type == "B"]),
        "C": len([d for d in DECISION_CATALOG if d.type == "C"]),
    }
    
    by_priority = {
        1: len([d for d in DECISION_CATALOG if d.priority == 1]),
        2: len([d for d in DECISION_CATALOG if d.priority == 2]),
        3: len([d for d in DECISION_CATALOG if d.priority == 3]),
        4: len([d for d in DECISION_CATALOG if d.priority == 4]),
    }
    
    by_category = {}
    for decision in DECISION_CATALOG:
        cat = decision.category
        if cat not in by_category:
            by_category[cat] = 0
        by_category[cat] += 1
    
    return {
        "total_decisions": total,
        "by_type": by_type,
        "by_priority": by_priority,
        "by_category": by_category,
    }


@router.get("/decisions")
def list_all_decisions() -> List[Dict]:
    """
    Lista todas las decisiones del catálogo con información básica.
    """
    return [
        {
            "code": d.code,
            "name": d.name,
            "type": d.type,
            "priority": d.priority,
            "category": d.category,
            "impact": d.impact,
        }
        for d in DECISION_CATALOG
    ]


@router.get("/decisions/{decision_code}")
def get_decision_detail(decision_code: str) -> Dict:
    """
    Obtiene el detalle de una decisión específica.
    """
    decision = get_decision_by_code(decision_code)
    
    if not decision:
        return {"error": "Decision not found"}
    
    return {
        "code": decision.code,
        "name": decision.name,
        "type": decision.type,
        "priority": decision.priority,
        "category": decision.category,
        "impact": decision.impact,
        "description": {
            "type_A": "Automática - Solo informa/calcula",
            "type_B": "Requiere autorización - Máximo 2 opciones",
            "type_C": "Derivación a profesional",
        }[f"type_{decision.type}"],
    }


@router.get("/category/{category}")
def get_decisions_by_category_endpoint(category: str) -> List[Dict]:
    """
    Lista decisiones de una categoría específica.
    """
    decisions = get_decisions_by_category(category)
    
    return [
        {
            "code": d.code,
            "name": d.name,
            "type": d.type,
            "priority": d.priority,
        }
        for d in decisions
    ]


@router.get("/priority/{priority}")
def get_decisions_by_priority_endpoint(priority: int) -> List[Dict]:
    """
    Lista decisiones de una prioridad específica.
    """
    decisions = get_decisions_by_priority(priority)
    
    return [
        {
            "code": d.code,
            "name": d.name,
            "type": d.type,
            "category": d.category,
        }
        for d in decisions
    ]
