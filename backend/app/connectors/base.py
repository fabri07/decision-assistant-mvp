from abc import ABC, abstractmethod
from typing import Any, Dict, Optional


class BaseConnector(ABC):
    channel: str

    @abstractmethod
    def receive_event(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Raw event handler for inbound payloads."""

    @abstractmethod
    def send_message(self, to: str, text: str, attachments: Optional[list] = None) -> Dict[str, Any]:
        """Send outbound messages through the provider."""

    @abstractmethod
    def normalize(self, event: Dict[str, Any]) -> Dict[str, Any]:
        """Normalize raw events into a common schema."""