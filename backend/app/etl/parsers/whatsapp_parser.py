"""
WhatsApp Text Parser - Extrae pedidos, reclamos y contexto operativo.
Parsea exports de chat y texto copiado.
"""
import re
from datetime import datetime
from typing import List, Dict, Any, Optional
from pathlib import Path
import logging

logger = logging.getLogger(__name__)

# Patrones de mensajes de WhatsApp
# Formato: [DD/MM/YYYY, HH:MM:SS] Nombre: Mensaje
WHATSAPP_PATTERN = re.compile(
    r"\[?(\d{1,2}/\d{1,2}/\d{2,4}),?\s*(\d{1,2}:\d{2}(?::\d{2})?(?:\s*[ap]\.?m\.?)?)\]?\s*-?\s*(.*?):\s*(.+)",
    re.IGNORECASE
)

# Patrones para detectar intenciones en mensajes
INTENT_PATTERNS = {
    "pedido": [
        r"(?:necesito|quiero|mandame|enviame|pasame)\s+(\d+)\s*(?:de|x)?\s*(.+)",
        r"pedido[:\s]+(.+)",
        r"(\d+)\s*(?:unidad(?:es)?|u)\s*(?:de)?\s*(.+)",
    ],
    "reclamo": [
        r"(?:falta|no\s*llego|incompleto|roto|dañado)",
        r"(?:problema|error|mal|equivocado)",
        r"(?:devoluci[oó]n|cambio|reembolso)",
    ],
    "consulta_precio": [
        r"(?:cu[aá]nto\s*(?:sale|cuesta|est[aá]))",
        r"(?:precio|cotizaci[oó]n)",
        r"(?:lista\s*de\s*precios)",
    ],
    "consulta_stock": [
        r"(?:ten[eé]s|hay|qued[aá])",
        r"(?:stock|disponible|disponibilidad)",
    ],
    "confirmacion": [
        r"(?:ok|listo|perfecto|dale|bien|genial)",
        r"(?:confirm[oa]|acepto)",
    ],
}

# Patrones para extraer cantidades y productos
QUANTITY_PATTERN = re.compile(
    r"(\d+(?:[.,]\d+)?)\s*(?:kg|kilos?|lt?|litros?|u(?:nid(?:ades?)?)?|packs?|cajas?|docenas?)?\s*(?:de|x)?\s*(.+)",
    re.IGNORECASE
)


def parse_whatsapp_export(file_path: Path) -> Dict[str, Any]:
    """
    Parsea un archivo de export de WhatsApp.
    """
    result = {
        "messages": [],
        "summary": {},
        "extracted_orders": [],
        "extracted_complaints": [],
    }
    
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()
        
        messages = parse_whatsapp_text(content)
        result["messages"] = messages
        
        # Analizar mensajes
        result["summary"] = summarize_conversation(messages)
        result["extracted_orders"] = extract_orders(messages)
        result["extracted_complaints"] = extract_complaints(messages)
        
    except Exception as e:
        logger.error(f"Error parsing WhatsApp export: {e}")
        result["error"] = str(e)
    
    return result


def parse_whatsapp_text(text: str) -> List[Dict[str, Any]]:
    """
    Parsea texto de WhatsApp (puede ser export o copiado).
    """
    messages = []
    lines = text.split("\n")
    
    current_message = None
    
    for line in lines:
        line = line.strip()
        if not line:
            continue
        
        match = WHATSAPP_PATTERN.match(line)
        
        if match:
            # Nuevo mensaje
            if current_message:
                messages.append(current_message)
            
            date_str, time_str, sender, content = match.groups()
            
            current_message = {
                "date": date_str,
                "time": time_str,
                "sender": sender.strip(),
                "content": content.strip(),
                "intent": detect_intent(content),
            }
        elif current_message:
            # Continuación del mensaje anterior
            current_message["content"] += " " + line
    
    if current_message:
        messages.append(current_message)
    
    # Si no matcheó ningún patrón, tratar como texto libre
    if not messages and text.strip():
        messages.append({
            "date": None,
            "time": None,
            "sender": "unknown",
            "content": text.strip(),
            "intent": detect_intent(text),
        })
    
    return messages


def detect_intent(text: str) -> Optional[str]:
    """
    Detecta la intención del mensaje.
    """
    text_lower = text.lower()
    
    for intent, patterns in INTENT_PATTERNS.items():
        for pattern in patterns:
            if re.search(pattern, text_lower):
                return intent
    
    return None


def extract_orders(messages: List[Dict]) -> List[Dict[str, Any]]:
    """
    Extrae pedidos de los mensajes.
    """
    orders = []
    
    for msg in messages:
        if msg.get("intent") == "pedido" or "pedido" in msg.get("content", "").lower():
            content = msg["content"]
            
            # Intentar extraer cantidad y producto
            match = QUANTITY_PATTERN.search(content)
            if match:
                quantity_str, product = match.groups()
                try:
                    quantity = float(quantity_str.replace(",", "."))
                except ValueError:
                    quantity = 1
                
                orders.append({
                    "raw_text": content,
                    "quantity": quantity,
                    "product": product.strip()[:100],  # Limitar longitud
                    "sender": msg.get("sender"),
                    "date": msg.get("date"),
                    "time": msg.get("time"),
                })
            else:
                # Pedido sin cantidad clara
                orders.append({
                    "raw_text": content,
                    "quantity": None,
                    "product": content[:100],
                    "sender": msg.get("sender"),
                    "date": msg.get("date"),
                    "time": msg.get("time"),
                })
    
    return orders


def extract_complaints(messages: List[Dict]) -> List[Dict[str, Any]]:
    """
    Extrae reclamos de los mensajes.
    """
    complaints = []
    
    for msg in messages:
        if msg.get("intent") == "reclamo":
            complaints.append({
                "raw_text": msg["content"],
                "sender": msg.get("sender"),
                "date": msg.get("date"),
                "time": msg.get("time"),
            })
    
    return complaints


def summarize_conversation(messages: List[Dict]) -> Dict[str, Any]:
    """
    Resume la conversación.
    """
    intents = [m.get("intent") for m in messages if m.get("intent")]
    senders = list(set(m.get("sender") for m in messages if m.get("sender")))
    
    from collections import Counter
    intent_counts = Counter(intents)
    
    return {
        "total_messages": len(messages),
        "unique_senders": len(senders),
        "senders": senders[:5],
        "intent_distribution": dict(intent_counts),
        "has_orders": "pedido" in intents,
        "has_complaints": "reclamo" in intents,
    }
