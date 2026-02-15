"""
AFIP Connector - Normaliza alertas de AFIP/facturación electrónica.
"""
import logging
from typing import Any, Dict, Optional

from app.connectors.base import BaseConnector

logger = logging.getLogger(__name__)


class AfipConnector(BaseConnector):
    """Conector para alertas de AFIP y facturación electrónica."""
    channel = "afip"

    def receive_event(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Recibe alerta de AFIP vía n8n."""
        return {
            "alert_type": payload.get("alert_type", "vencimiento_iva"),
            "due_date": payload.get("due_date", ""),
            "amount": payload.get("amount"),
            "tax_type": payload.get("tax_type", ""),
            "period": payload.get("period", ""),
            "description": payload.get("description", ""),
            "raw": payload,
        }

    def send_message(self, to: str, text: str, attachments: Optional[list] = None) -> Dict[str, Any]:
        """No aplica para AFIP."""
        return {"status": "not_applicable"}

    def normalize(self, event: Dict[str, Any]) -> Dict[str, Any]:
        """Normaliza alerta AFIP a schema común."""
        return {
            "channel": self.channel,
            "event_type": event.get("alert_type", "unknown"),
            "due_date": event.get("due_date"),
            "amount": event.get("amount"),
            "tax_type": event.get("tax_type"),
            "period": event.get("period"),
            "description": event.get("description"),
            "timestamp": event.get("timestamp"),
        }
