"""
Instagram/Facebook Connector - Normaliza mensajes de redes sociales (DM, comentarios, menciones).
"""
import logging
from typing import Any, Dict, Optional

from app.connectors.base import BaseConnector

logger = logging.getLogger(__name__)


class InstagramConnector(BaseConnector):
    """Conector para mensajes de Instagram y Facebook."""
    channel = "instagram"

    def receive_event(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Recibe mensaje de IG/FB vía n8n."""
        return {
            "platform": payload.get("platform", "instagram"),
            "message_type": payload.get("message_type", "dm"),
            "sender_name": payload.get("sender_name", ""),
            "sender_id": payload.get("sender_id", ""),
            "content": payload.get("content", ""),
            "post_id": payload.get("post_id"),
            "is_story_reply": payload.get("is_story_reply", False),
            "raw": payload,
        }

    def send_message(self, to: str, text: str, attachments: Optional[list] = None) -> Dict[str, Any]:
        """Enviar respuesta por DM de Instagram/Facebook (requiere API token)."""
        logger.info(f"Instagram send_message to {to}: {text[:50]}")
        return {"status": "queued", "channel": self.channel}

    def normalize(self, event: Dict[str, Any]) -> Dict[str, Any]:
        """Normaliza mensaje de redes a schema común."""
        return {
            "channel": event.get("platform", self.channel),
            "event_type": event.get("message_type", "dm"),
            "sender_name": event.get("sender_name"),
            "sender_id": event.get("sender_id"),
            "content": event.get("content", ""),
            "post_id": event.get("post_id"),
            "is_story_reply": event.get("is_story_reply", False),
            "timestamp": event.get("timestamp"),
        }
