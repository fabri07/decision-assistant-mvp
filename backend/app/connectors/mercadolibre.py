"""
MercadoLibre Connector - Normaliza eventos de MercadoLibre (ventas, preguntas, stock).
"""
import logging
from typing import Any, Dict, Optional

from app.connectors.base import BaseConnector

logger = logging.getLogger(__name__)


class MercadoLibreConnector(BaseConnector):
    """Conector para eventos de MercadoLibre."""
    channel = "mercadolibre"

    def receive_event(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Recibe evento raw de MercadoLibre vía n8n."""
        return {
            "event_subtype": payload.get("event_subtype", "sale"),
            "item_id": payload.get("item_id", ""),
            "order_id": payload.get("order_id"),
            "question_text": payload.get("question_text"),
            "quantity_sold": payload.get("quantity_sold"),
            "price": payload.get("price"),
            "current_stock": payload.get("current_stock"),
            "raw": payload,
        }

    def send_message(self, to: str, text: str, attachments: Optional[list] = None) -> Dict[str, Any]:
        """Enviar respuesta a pregunta de MercadoLibre (requiere API token)."""
        logger.info(f"MercadoLibre send_message to {to}: {text[:50]}")
        return {"status": "queued", "channel": self.channel}

    def normalize(self, event: Dict[str, Any]) -> Dict[str, Any]:
        """Normaliza evento de ML a schema común."""
        return {
            "channel": self.channel,
            "event_type": event.get("event_subtype", "unknown"),
            "item_id": event.get("item_id"),
            "order_id": event.get("order_id"),
            "content": event.get("question_text", ""),
            "amount": event.get("price"),
            "quantity": event.get("quantity_sold"),
            "stock": event.get("current_stock"),
            "timestamp": event.get("timestamp"),
        }
