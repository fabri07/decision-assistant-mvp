"""
Procesador de Lenguaje Natural (NLP) con spaCy.
Modelo español para Asistente Operativo - Argentina.

Funcionalidades:
- Extracción de entidades (dinero, fechas, cantidades)
- Clasificación de intención
- Normalización de argentinismos
"""

import re
import os
from typing import Dict, List, Optional, Tuple
from pathlib import Path

# Lazy loading de spaCy para evitar errores si no está instalado
_nlp = None
_textcat_nlp = None
MODEL_DIR = Path(__file__).parent / "nlp_model"


def _get_nlp():
    """Carga lazy del modelo spaCy."""
    global _nlp
    if _nlp is None:
        try:
            import spacy
            _nlp = spacy.load("es_core_news_md")
        except OSError:
            # Si no está el modelo, intentar descargarlo
            import subprocess
            subprocess.run(["python", "-m", "spacy", "download", "es_core_news_md"])
            import spacy
            _nlp = spacy.load("es_core_news_md")
    return _nlp


def _get_textcat():
    """Carga el modelo de clasificación de texto entrenado."""
    global _textcat_nlp
    if _textcat_nlp is None:
        if MODEL_DIR.exists():
            import spacy
            _textcat_nlp = spacy.load(MODEL_DIR)
        else:
            # Si no existe el modelo entrenado, devolver None
            return None
    return _textcat_nlp


# =============================================================================
# NORMALIZACIÓN DE ARGENTINISMOS
# =============================================================================

ARGENTINISMOS = {
    # Dinero
    "guita": "dinero",
    "mango": "peso",
    "mangos": "pesos",
    "luca": "mil pesos",
    "lucas": "miles de pesos",
    "palo": "millón",
    "palos": "millones",
    "verdes": "dólares",
    "verde": "dólar",
    
    # Trabajo/Negocio
    "laburo": "trabajo",
    "laburar": "trabajar",
    "labura": "trabaja",
    "curro": "trabajo",
    "currar": "trabajar",
    "afanar": "robar",
    "afano": "robo",
    "morfi": "comida",
    "morfar": "comer",
    
    # Situaciones
    "quilombo": "problema",
    "bardo": "problema",
    "pálida": "mala situación",
    "garrón": "problema",
    "jodido": "difícil",
    "al pedo": "sin sentido",
    "al toque": "inmediatamente",
    "de una": "de acuerdo",
    "piola": "bueno",
    "copado": "bueno",
    "groso": "excelente",
    
    # Abreviaciones comunes
    "xq": "porque",
    "x": "por",
    "q": "que",
    "tmb": "también",
    "tb": "también",
    "dsp": "después",
    "msj": "mensaje",
    "cel": "celular",
    "info": "información",
}

ABREVIACIONES_DINERO = {
    "k": 1000,
    "K": 1000,
    "mil": 1000,
    "luca": 1000,
    "lucas": 1000,
    "palo": 1000000,
    "palos": 1000000,
    "M": 1000000,
    "millon": 1000000,
    "millón": 1000000,
}


def normalize_text(text: str) -> str:
    """
    Normaliza texto con argentinismos y abreviaciones.
    
    Args:
        text: Texto original
        
    Returns:
        Texto normalizado
    """
    normalized = text.lower()
    
    for arg, replacement in ARGENTINISMOS.items():
        # Usar word boundaries para evitar reemplazos parciales
        pattern = r'\b' + re.escape(arg) + r'\b'
        normalized = re.sub(pattern, replacement, normalized, flags=re.IGNORECASE)
    
    return normalized


# =============================================================================
# EXTRACCIÓN DE ENTIDADES
# =============================================================================

# Patrones para extracción de montos
MONEY_PATTERNS = [
    # $50000, $ 50.000, $50,000
    r'\$\s*([0-9]{1,3}(?:[.,][0-9]{3})*(?:[.,][0-9]{2})?)',
    # 50000 pesos, 50.000 pesos
    r'([0-9]{1,3}(?:[.,][0-9]{3})*)\s*(?:pesos?|ars)',
    # 50k, 50K, 15mil
    r'([0-9]+)\s*([kK]|mil|luca[s]?|palo[s]?)',
    # Simple: número grande (4+ dígitos) solo
    r'\b([0-9]{4,})\b',
]

# Patrones para cantidades diarias/periódicas
DAILY_PATTERNS = [
    r'([0-9]+(?:[.,][0-9]+)?)\s*(?:por|x)\s*(?:día|dia)',
    r'([0-9]+(?:[.,][0-9]+)?)\s*(?:diario|diaria|diarios|diarias)',
    r'vendo?\s*(?:\$?\s*)?([0-9]+(?:[.,][0-9]+)?)',
]

# Patrones para porcentajes
PERCENT_PATTERNS = [
    r'([0-9]+(?:[.,][0-9]+)?)\s*%',
    r'([0-9]+(?:[.,][0-9]+)?)\s*por\s*ciento',
]


def parse_number(text: str) -> Optional[float]:
    """Convierte texto numérico a float."""
    try:
        # Limpiar separadores de miles
        cleaned = text.replace(".", "").replace(",", ".")
        return float(cleaned)
    except ValueError:
        return None


def extract_money(text: str) -> List[float]:
    """
    Extrae montos de dinero del texto.
    
    Args:
        text: Texto a analizar
        
    Returns:
        Lista de montos encontrados
    """
    amounts = []
    
    # Patrón con símbolo $
    for match in re.finditer(r'\$\s*([0-9]{1,3}(?:[.,][0-9]{3})*(?:[.,][0-9]{2})?)', text):
        amount = parse_number(match.group(1))
        if amount:
            amounts.append(amount)
    
    # Patrón con "pesos"
    for match in re.finditer(r'([0-9]{1,3}(?:[.,][0-9]{3})*)\s*(?:pesos?|ars)', text.lower()):
        amount = parse_number(match.group(1))
        if amount:
            amounts.append(amount)
    
    # Patrón con multiplicadores (50k, 15mil, etc.)
    for match in re.finditer(r'([0-9]+)\s*([kK]|mil|lucas?|palos?)', text):
        base = float(match.group(1))
        multiplier = ABREVIACIONES_DINERO.get(match.group(2).lower(), 1)
        amounts.append(base * multiplier)
    
    # Remover duplicados y ordenar
    return sorted(set(amounts), reverse=True)


def extract_daily_amount(text: str) -> Optional[float]:
    """
    Extrae montos diarios del texto.
    
    Args:
        text: Texto a analizar
        
    Returns:
        Monto diario si se encuentra
    """
    lower_text = text.lower()
    
    for pattern in DAILY_PATTERNS:
        match = re.search(pattern, lower_text)
        if match:
            amount = parse_number(match.group(1))
            if amount:
                return amount
    
    return None


def extract_percentages(text: str) -> List[float]:
    """
    Extrae porcentajes del texto.
    
    Args:
        text: Texto a analizar
        
    Returns:
        Lista de porcentajes encontrados
    """
    percentages = []
    
    for pattern in PERCENT_PATTERNS:
        for match in re.finditer(pattern, text.lower()):
            pct = parse_number(match.group(1))
            if pct:
                percentages.append(pct)
    
    return percentages


def extract_entities(text: str) -> Dict:
    """
    Extrae todas las entidades relevantes del mensaje.
    
    Args:
        text: Mensaje del usuario
        
    Returns:
        Diccionario con entidades extraídas:
        - money: Lista de montos
        - daily_amount: Monto diario si existe
        - percentages: Lista de porcentajes
        - dates: Lista de fechas (via spaCy)
        - normalized_text: Texto normalizado
    """
    normalized = normalize_text(text)
    
    result = {
        "money": extract_money(text),
        "daily_amount": extract_daily_amount(text),
        "percentages": extract_percentages(text),
        "dates": [],
        "normalized_text": normalized,
    }
    
    # Usar spaCy para entidades adicionales
    try:
        nlp = _get_nlp()
        doc = nlp(text)
        
        for ent in doc.ents:
            if ent.label_ == "DATE":
                result["dates"].append(ent.text)
            elif ent.label_ == "MONEY" and not result["money"]:
                # Si spaCy detecta dinero y no encontramos con regex
                amount = parse_number(re.sub(r'[^\d.,]', '', ent.text))
                if amount:
                    result["money"].append(amount)
    except Exception:
        # Si falla spaCy, seguir con lo que tenemos
        pass
    
    return result


# =============================================================================
# CLASIFICACIÓN DE INTENCIÓN
# =============================================================================

def classify_intent(text: str) -> Optional[Dict]:
    """
    Clasifica la intención del mensaje usando el modelo entrenado.
    
    Args:
        text: Mensaje del usuario
        
    Returns:
        Diccionario con:
        - category: Categoría detectada
        - confidence: Nivel de confianza (0-1)
        - all_scores: Scores de todas las categorías
        
        None si no hay modelo entrenado
    """
    textcat = _get_textcat()
    
    if textcat is None:
        # Si no hay modelo, intentar clasificación por similitud semántica
        return classify_by_similarity(text)
    
    doc = textcat(text)
    
    if not doc.cats:
        return None
    
    # Obtener categoría con mayor score
    best_cat = max(doc.cats.items(), key=lambda x: x[1])
    
    return {
        "category": best_cat[0],
        "confidence": best_cat[1],
        "all_scores": dict(doc.cats),
    }


def classify_by_similarity(text: str) -> Optional[Dict]:
    """
    Clasificación de fallback usando similitud semántica.
    Compara el texto con descripciones de cada categoría.
    """
    try:
        nlp = _get_nlp()
    except Exception:
        return None
    
    # Descripciones semánticas de cada categoría
    CATEGORY_DESCRIPTIONS = {
        "caja": "dinero efectivo plata pago deuda retiro préstamo crédito faltante liquidez",
        "stock": "producto mercadería inventario compra proveedor stock quiebre vencimiento",
        "precios": "precio margen costo venta ganancia remarcar actualizar aumentar bajar",
        "operacion": "turno horario tarea equipo personal abrir cerrar empleado trabajo",
        "ventas": "vender facturar cliente ticket venta comprar negocio comercio",
        "costos": "servicio luz agua internet alquiler gasto costo fijo mensual",
        "integraciones": "whatsapp mercadolibre sistema pos erp conectar integrar automatizar",
        "atencion": "cliente atención mensaje respuesta chat rápido plantilla faq",
        "marketing": "promo publicidad instagram redes cartel combo oferta reseña",
        "logistica": "envío entrega delivery zona ruta empaquetado despacho",
        "procesos": "procedimiento paso checklist documento proceso manual sop",
        "informacion": "inflación dólar economía tasa dato actual hoy información",
    }
    
    normalized_text = normalize_text(text)
    doc = nlp(normalized_text)
    
    scores = {}
    for category, description in CATEGORY_DESCRIPTIONS.items():
        cat_doc = nlp(description)
        similarity = doc.similarity(cat_doc)
        scores[category] = similarity
    
    if not scores:
        return None
    
    best_cat = max(scores.items(), key=lambda x: x[1])
    
    return {
        "category": best_cat[0],
        "confidence": best_cat[1],
        "all_scores": scores,
    }


# =============================================================================
# ENTRENAMIENTO DEL MODELO
# =============================================================================

def train_classifier(output_dir: Optional[Path] = None, n_iter: int = 30):
    """
    Entrena el clasificador de texto con los datos de entrenamiento.
    
    Args:
        output_dir: Directorio donde guardar el modelo
        n_iter: Número de iteraciones de entrenamiento
    """
    import spacy
    from spacy.training import Example
    import random
    
    from app.services.training_data import TRAINING_DATA, CATEGORIES
    
    if output_dir is None:
        output_dir = MODEL_DIR
    
    # Crear modelo base
    nlp = spacy.load("es_core_news_md")
    
    # Agregar text categorizer
    if "textcat_multilabel" not in nlp.pipe_names:
        textcat = nlp.add_pipe("textcat_multilabel", last=True)
    else:
        textcat = nlp.get_pipe("textcat_multilabel")
    
    # Agregar labels
    for cat in CATEGORIES:
        textcat.add_label(cat)
    
    # Preparar datos de entrenamiento
    train_examples = []
    for text, cats in TRAINING_DATA:
        doc = nlp.make_doc(text)
        example = Example.from_dict(doc, {"cats": cats})
        train_examples.append(example)
    
    # Entrenar solo el textcat
    other_pipes = [pipe for pipe in nlp.pipe_names if pipe != "textcat_multilabel"]
    with nlp.disable_pipes(*other_pipes):
        optimizer = nlp.begin_training()
        
        for i in range(n_iter):
            random.shuffle(train_examples)
            losses = {}
            
            for batch in spacy.util.minibatch(train_examples, size=8):
                nlp.update(batch, drop=0.2, losses=losses, sgd=optimizer)
            
            if (i + 1) % 10 == 0:
                print(f"Iteración {i+1}/{n_iter}, Loss: {losses.get('textcat_multilabel', 0):.4f}")
    
    # Guardar modelo
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    nlp.to_disk(output_dir)
    print(f"✅ Modelo guardado en: {output_dir}")
    
    return nlp


# =============================================================================
# FUNCIÓN PRINCIPAL PARA INTEGRACIÓN
# =============================================================================

def process_message(text: str) -> Dict:
    """
    Procesa un mensaje completo: normaliza, extrae entidades y clasifica.
    
    Args:
        text: Mensaje del usuario
        
    Returns:
        Diccionario con:
        - entities: Entidades extraídas
        - intent: Clasificación de intención
        - normalized: Texto normalizado
    """
    entities = extract_entities(text)
    intent = classify_intent(text)
    
    return {
        "entities": entities,
        "intent": intent,
        "normalized": entities.get("normalized_text", text),
    }
