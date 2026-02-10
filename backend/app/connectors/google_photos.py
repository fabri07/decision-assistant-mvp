from typing import Any, Dict, Optional

from app.connectors.base import BaseConnector


class GooglePhotosConnector(BaseConnector):
    channel = "google_photos"

    def receive_event(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        return payload

    def send_message(self, to: str, text: str, attachments: Optional[list] = None) -> Dict[str, Any]:
        return {"status": "read_only"}

    def normalize(self, event: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "channel": self.channel,
            "user_id": event.get("user_id"),
            "text": event.get("album", ""),
            "attachments": event.get("photos", []),
            "timestamp": event.get("timestamp"),
        }