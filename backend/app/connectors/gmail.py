from typing import Any, Dict, Optional

from app.connectors.base import BaseConnector


class GmailConnector(BaseConnector):
    channel = "gmail"

    def receive_event(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        return payload

    def send_message(self, to: str, text: str, attachments: Optional[list] = None) -> Dict[str, Any]:
        return {
            "to": to,
            "body": text,
            "attachments": attachments or [],
            "status": "draft",
        }

    def normalize(self, event: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "channel": self.channel,
            "user_id": event.get("from"),
            "text": event.get("snippet", ""),
            "attachments": event.get("attachments", []),
            "timestamp": event.get("timestamp"),
        }