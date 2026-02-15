"""
Bank Connector - Normaliza notificaciones bancarias (transferencias, pagos, débitos).
"""
import logging
from typing import Any, Dict, Optional

from app.connectors.base import BaseConnector

logger = logging.getLogger(__name__)


class BankConnector(BaseConnector):
    """Conector para notificaciones bancarias por email/API."""
    channel = "bank"

    def receive_event(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Recibe notificación bancaria vía n8n."""
        return {
            "bank_name": payload.get("bank_name", ""),
            "notification_type": payload.get("notification_type", "transfer_in"),
            "amount": payload.get("amount", 0.0),
            "currency": payload.get("currency", "ARS"),
            "description": payload.get("description", ""),
            "sender_or_recipient": payload.get("sender_or_recipient", ""),
            "date": payload.get("date", ""),
            "raw": payload,
        }

    def send_message(self, to: str, text: str, attachments: Optional[list] = None) -> Dict[str, Any]:
        """No aplica para notificaciones bancarias."""
        return {"status": "not_applicable"}

    def normalize(self, event: Dict[str, Any]) -> Dict[str, Any]:
        """Normaliza notificación bancaria a schema común."""
        return {
            "channel": self.channel,
            "event_type": event.get("notification_type", "unknown"),
            "bank": event.get("bank_name"),
            "amount": event.get("amount"),
            "currency": event.get("currency", "ARS"),
            "description": event.get("description"),
            "counterpart": event.get("sender_or_recipient"),
            "date": event.get("date"),
            "timestamp": event.get("timestamp"),
        }
