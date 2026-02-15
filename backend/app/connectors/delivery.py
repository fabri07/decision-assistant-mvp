"""
Delivery Connector - Normaliza pedidos de plataformas de delivery (Rappi, PedidosYa, etc).
"""
import logging
from typing import Any, Dict, Optional

from app.connectors.base import BaseConnector

logger = logging.getLogger(__name__)


class DeliveryConnector(BaseConnector):
    """Conector genérico para plataformas de delivery."""
    channel = "delivery"

    def receive_event(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Recibe evento de plataforma delivery vía n8n."""
        return {
            "platform": payload.get("platform", "rappi"),
            "order_id": payload.get("order_id", ""),
            "order_status": payload.get("order_status", "new"),
            "items": payload.get("items", []),
            "total": payload.get("total", 0.0),
            "customer_name": payload.get("customer_name", ""),
            "delivery_address": payload.get("delivery_address", ""),
            "estimated_time": payload.get("estimated_time"),
            "raw": payload,
        }

    def send_message(self, to: str, text: str, attachments: Optional[list] = None) -> Dict[str, Any]:
        """No aplica directamente para delivery."""
        return {"status": "not_applicable"}

    def normalize(self, event: Dict[str, Any]) -> Dict[str, Any]:
        """Normaliza evento de delivery a schema común."""
        return {
            "channel": self.channel,
            "platform": event.get("platform"),
            "event_type": event.get("order_status", "new"),
            "order_id": event.get("order_id"),
            "items": event.get("items", []),
            "total": event.get("total"),
            "customer_name": event.get("customer_name"),
            "delivery_address": event.get("delivery_address"),
            "estimated_time": event.get("estimated_time"),
            "timestamp": event.get("timestamp"),
        }
