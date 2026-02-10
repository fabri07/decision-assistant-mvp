from typing import Any, Dict, Optional

from app.connectors.base import BaseConnector


class WhatsAppConnector(BaseConnector):
    channel = "whatsapp"

    def receive_event(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        return payload

    def send_message(self, to: str, text: str, attachments: Optional[list] = None) -> Dict[str, Any]:
        return {
            "to": to,
            "text": text,
            "attachments": attachments or [],
            "status": "queued",
        }

    def normalize(self, event: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "channel": self.channel,
            "user_id": event.get("from"),
            "text": event.get("text", ""),
            "attachments": event.get("attachments", []),
            "timestamp": event.get("timestamp"),
        }