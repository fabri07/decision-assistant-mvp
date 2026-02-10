"""
Guardia Regulatoria (Capa 0) - Hard Rules
=========================================

Esta capa NUNCA es delegada a ML/LLM.
Detecta temas sensibles y deriva automáticamente a Tipo C.

Reglas:
- AFIP / impuestos / facturación electrónica → Derivar contador
- CNV / inversiones / bolsa → Derivar asesor financiero
- Legal / contratos / demandas → Derivar abogado
- Créditos / préstamos bancarios → Derivar banco/contador
- Missing data crítica → Pedir datos antes de continuar
"""
import re
from typing import Dict, Tuple, Optional, List
from dataclasses import dataclass


@dataclass
class RegulatoryResult:
    """Resultado de la evaluación regulatoria."""
    blocked: bool
    reason: Optional[str] = None
    derivation_type: Optional[str] = None  # 'contador', 'abogado', 'asesor_financiero', 'banco'
    agent_message: Optional[str] = None
    missing_data: bool = False
    missing_fields: Optional[List[str]] = None


# Patrones para detección de temas sensibles
REGULATORY_PATTERNS = {
    "afip": {
        "patterns": [
            r"\bafip\b",
            r"\bmonotributo\b",
            r"\biva\b",
            r"\bimpuesto[s]?\b",
            r"\bfactura[s]?\s+(electr[oó]nica|e|tipo\s*[abc])\b",
            r"\bresponsable\s+inscripto\b",
            r"\bingresos\s+brutos\b",
            r"\bganancias\b",
            r"\bsipa\s*\b",
            r"\baportes\b",
            r"\bcontribuciones\b",
            r"\bretencion(es)?\b",
            r"\bpercepcion(es)?\b",
            r"\bdeclaraci[oó]n\s+jurada\b",
            r"\bvep\b",
            r"\bclave\s+fiscal\b",
        ],
        "derivation": "contador",
        "message": "Esto es un tema impositivo/fiscal. Te recomiendo consultarlo con tu contador que conoce tu situación tributaria específica.",
    },
    "legal": {
        "patterns": [
            r"\babogado\b",
            r"\bdemanda\b",
            r"\bjuicio\b",
            r"\bcontrato[s]?\b",
            r"\blegal\b",
            r"\bley\b",
            r"\bnormativa\b",
            r"\bhabilitaci[oó]n\b",
            r"\bbromatolog[ií]a\b",
            r"\binspecci[oó]n\b",
            r"\bclausura\b",
            r"\bmulta[s]?\b",
            r"\bintimaci[oó]n\b",
            r"\bdesalojo\b",
            r"\bdespido\b",
            r"\bindemnizaci[oó]n\b",
        ],
        "derivation": "abogado",
        "message": "Esto es un tema legal que requiere asesoramiento profesional. Te sugiero consultar con un abogado.",
    },
    "inversiones": {
        "patterns": [
            r"\bcnv\b",
            r"\binversi[oó]n(es)?\b",
            r"\bbolsa\b",
            r"\bacciones\b",
            r"\bbonos\b",
            r"\bcedear\b",
            r"\bfci\b",
            r"\bfondo[s]?\s+(com[uú]n|de\s+inversi[oó]n)\b",
            r"\bplazo\s+fijo\b",
            r"\bcripto\b",
            r"\bbitcoin\b",
            r"\busd\s*link\b",
            r"\bd[oó]lar\s+mep\b",
            r"\bcontado\s+con\s+liqui\b",
        ],
        "derivation": "asesor_financiero",
        "message": "Las inversiones requieren análisis de tu perfil de riesgo y situación financiera completa. Te recomiendo consultar con un asesor financiero matriculado.",
    },
    "creditos": {
        "patterns": [
            r"\bcr[eé]dito[s]?\s+(bancario|hipotecario|prendario)\b",
            r"\bpr[eé]stamo[s]?\s+bancario\b",
            r"\bhipoteca\b",
            r"\bleasing\b",
            r"\bgarant[ií]a[s]?\s+bancaria\b",
            r"\bcomex\b",
            r"\blínea\s+de\s+cr[eé]dito\b",
            r"\brefinanci(ar|aci[oó]n)\b",
            r"\bdeuda[s]?\s+bancaria\b",
        ],
        "derivation": "banco",
        "message": "Para créditos y productos bancarios, te conviene hablar directamente con tu banco o un contador que pueda ayudarte a armar la documentación.",
    },
}

# Campos mínimos requeridos por categoría
MINIMUM_DATA_REQUIREMENTS = {
    "caja": ["cash_now"],
    "stock": ["products"],  # Al menos debe tener productos cargados
    "compras": ["cash_now"],
    "gastos": ["cash_now", "rent_month"],
    "default": [],  # Para categorías sin requisitos específicos
}


def detect_regulatory_topic(message: str) -> Optional[Tuple[str, str, str]]:
    """
    Detecta si el mensaje contiene un tema regulatorio/sensible.
    
    Returns:
        Tupla (topic, derivation_type, message) o None
    """
    if not message:
        return None
    
    message_lower = message.lower()
    
    for topic, config in REGULATORY_PATTERNS.items():
        for pattern in config["patterns"]:
            if re.search(pattern, message_lower, re.IGNORECASE):
                return (topic, config["derivation"], config["message"])
    
    return None


def check_minimum_data(context: Dict, category: Optional[str] = None) -> Tuple[bool, List[str]]:
    """
    Verifica si hay datos mínimos suficientes para procesar.
    
    Args:
        context: Datos del negocio
        category: Categoría de la intención (si se conoce)
        
    Returns:
        Tupla (datos_suficientes, campos_faltantes)
    """
    if not context:
        return False, ["datos del negocio"]
    
    # Obtener requisitos según categoría
    requirements = MINIMUM_DATA_REQUIREMENTS.get(
        category, 
        MINIMUM_DATA_REQUIREMENTS["default"]
    )
    
    missing = []
    for field in requirements:
        value = context.get(field)
        if value is None:
            # Nombres amigables para los campos
            friendly_names = {
                "cash_now": "caja disponible",
                "products": "productos",
                "rent_month": "alquiler mensual",
                "sales_daily_avg": "ventas promedio",
            }
            missing.append(friendly_names.get(field, field))
    
    return len(missing) == 0, missing


def calculate_data_quality_score(context: Dict) -> float:
    """
    Calcula un score de calidad de datos (0.0 - 1.0).
    
    Factores:
    - Campos numéricos presentes y válidos
    - Antigüedad de los datos
    - Consistencia (ej: gastos < ventas)
    """
    if not context:
        return 0.0
    
    score = 0.0
    max_score = 0.0
    
    # Campos clave y su peso
    fields = {
        "cash_now": 0.2,
        "sales_daily_avg": 0.15,
        "rent_month": 0.1,
        "utilities_month": 0.05,
        "products": 0.15,
        "employees": 0.05,
        "archetype": 0.1,
        "cash_min_safe": 0.1,
        "owner_withdrawals_month": 0.1,
    }
    
    for field, weight in fields.items():
        max_score += weight
        value = context.get(field)
        
        if value is not None:
            # Validar que no sea negativo (para numéricos)
            if isinstance(value, (int, float)) and value >= 0:
                score += weight
            elif isinstance(value, (list, str)) and len(value) > 0:
                score += weight
            elif value:  # Para otros tipos
                score += weight * 0.5  # Medio punto si existe pero no es ideal
    
    # Bonus por consistencia
    if context.get("sales_daily_avg") and context.get("rent_month"):
        ventas_mes = float(context.get("sales_daily_avg", 0)) * 30
        alquiler = float(context.get("rent_month", 0))
        if ventas_mes > alquiler:  # Consistente
            score += 0.1
            max_score += 0.1
    
    return min(1.0, score / max_score) if max_score > 0 else 0.0


def regulatory_guard(
    message: str,
    context: Dict,
    intent_category: Optional[str] = None
) -> RegulatoryResult:
    """
    Capa 0: Guardia Regulatoria.
    
    Evalúa ANTES de cualquier procesamiento ML/reglas.
    Esta función NUNCA debe ser reemplazada por ML.
    
    Args:
        message: Mensaje del usuario
        context: Datos del negocio
        intent_category: Categoría detectada (si ya se conoce)
        
    Returns:
        RegulatoryResult indicando si está bloqueado y por qué
    """
    
    # 1. Detectar temas regulatorios/sensibles
    regulatory = detect_regulatory_topic(message)
    if regulatory:
        topic, derivation, agent_message = regulatory
        return RegulatoryResult(
            blocked=True,
            reason=f"tema_regulatorio:{topic}",
            derivation_type=derivation,
            agent_message=agent_message,
        )
    
    # 2. Verificar datos mínimos (si se conoce la categoría)
    if intent_category:
        has_data, missing = check_minimum_data(context, intent_category)
        if not has_data:
            return RegulatoryResult(
                blocked=True,
                reason="missing_data",
                missing_data=True,
                missing_fields=missing,
                agent_message=f"Para ayudarte con {intent_category} necesito que me digas: {', '.join(missing)}."
            )
    
    # 3. Todo OK - puede continuar
    return RegulatoryResult(blocked=False)


# Constantes para logging
DERIVATION_MESSAGES = {
    "contador": "Derivar a contador/asesor impositivo",
    "abogado": "Derivar a abogado",
    "asesor_financiero": "Derivar a asesor financiero matriculado",
    "banco": "Derivar a banco o contador",
}
