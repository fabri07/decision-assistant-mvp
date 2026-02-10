from typing import Any, Dict, Optional

from app.connectors.base import BaseConnector


class GoogleDriveConnector(BaseConnector):
    channel = "google_drive"

    def receive_event(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        return payload

    def send_message(self, to: str, text: str, attachments: Optional[list] = None) -> Dict[str, Any]:
        return {"status": "not_applicable"}

    def normalize(self, event: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "channel": self.channel,
            "user_id": event.get("user_id"),
            "text": event.get("action", ""),
            "attachments": event.get("files", []),
            "timestamp": event.get("timestamp"),
        }