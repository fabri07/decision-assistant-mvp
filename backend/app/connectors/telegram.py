"""
Telegram Connector - Normaliza mensajes de Telegram Bot.
"""
import logging
from typing import Any, Dict, Optional

from app.connectors.base import BaseConnector

logger = logging.getLogger(__name__)


class TelegramConnector(BaseConnector):
    """Conector para mensajes de Telegram Bot."""
    channel = "telegram"

    def receive_event(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Recibe mensaje de Telegram vía n8n."""
        return {
            "chat_id": payload.get("chat_id", ""),
            "sender_name": payload.get("sender_name", ""),
            "content": payload.get("content", ""),
            "is_group": payload.get("is_group", False),
            "has_photo": payload.get("has_photo", False),
            "photo_url": payload.get("photo_url"),
            "raw": payload,
        }

    def send_message(self, to: str, text: str, attachments: Optional[list] = None) -> Dict[str, Any]:
        """Enviar mensaje por Telegram Bot (requiere bot token)."""
        logger.info(f"Telegram send_message to {to}: {text[:50]}")
        return {"status": "queued", "channel": self.channel}

    def normalize(self, event: Dict[str, Any]) -> Dict[str, Any]:
        """Normaliza mensaje de Telegram a schema común."""
        return {
            "channel": self.channel,
            "event_type": "message",
            "chat_id": event.get("chat_id"),
            "sender_name": event.get("sender_name"),
            "content": event.get("content", ""),
            "is_group": event.get("is_group", False),
            "has_photo": event.get("has_photo", False),
            "photo_url": event.get("photo_url"),
            "timestamp": event.get("timestamp"),
        }
