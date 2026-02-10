from typing import Any, Dict, Optional

from app.connectors.base import BaseConnector


class GoogleSheetsConnector(BaseConnector):
    channel = "google_sheets"

    def receive_event(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        return payload

    def send_message(self, to: str, text: str, attachments: Optional[list] = None) -> Dict[str, Any]:
        return {"status": "not_applicable"}

    def normalize(self, event: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "channel": self.channel,
            "user_id": event.get("user_id"),
            "text": event.get("title", ""),
            "attachments": event.get("sheets", []),
            "timestamp": event.get("timestamp"),
        }