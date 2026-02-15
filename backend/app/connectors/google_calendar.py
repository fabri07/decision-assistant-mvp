"""
Google Calendar Connector - Solo conector, sin procesador de eventos.
Permite listar, obtener y crear eventos via Google Calendar API.
"""
import logging
from datetime import datetime
from typing import Any, Dict, List, Optional

from app.connectors.base import BaseConnector

logger = logging.getLogger(__name__)

CALENDAR_API_BASE = "https://www.googleapis.com/calendar/v3"


class GoogleCalendarConnector(BaseConnector):
    channel = "google_calendar"

    def __init__(self, access_token: Optional[str] = None):
        self._access_token = access_token

    def receive_event(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        return payload

    def send_message(self, to: str, text: str, attachments: Optional[list] = None) -> Dict[str, Any]:
        return {"status": "not_applicable"}

    def normalize(self, event: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "channel": self.channel,
            "user_id": event.get("user_id"),
            "text": event.get("summary", ""),
            "attachments": [],
            "timestamp": event.get("timestamp"),
        }

    # =========================================================================
    # API Methods (requieren access_token)
    # =========================================================================

    def _get_client(self):
        if not self._access_token:
            raise ValueError("Access token required - connect via OAuth first")
        from app.connectors.google_oauth import GoogleOAuthHelper
        oauth = GoogleOAuthHelper()
        return oauth.get_authenticated_client(self._access_token)

    def list_events(
        self,
        time_min: Optional[str] = None,
        time_max: Optional[str] = None,
        max_results: int = 50,
        calendar_id: str = "primary",
    ) -> List[Dict]:
        """Lista eventos del calendario."""
        client = self._get_client()
        params = {
            "maxResults": max_results,
            "singleEvents": True,
            "orderBy": "startTime",
        }
        if time_min:
            params["timeMin"] = time_min
        if time_max:
            params["timeMax"] = time_max

        response = client.get(f"{CALENDAR_API_BASE}/calendars/{calendar_id}/events", params=params)
        if response.status_code != 200:
            logger.error(f"Calendar list_events failed: {response.status_code}")
            return []

        data = response.json()
        return [self._normalize_event(e) for e in data.get("items", [])]

    def get_event(self, event_id: str, calendar_id: str = "primary") -> Optional[Dict]:
        """Obtiene un evento específico."""
        client = self._get_client()
        response = client.get(f"{CALENDAR_API_BASE}/calendars/{calendar_id}/events/{event_id}")
        if response.status_code != 200:
            return None
        return self._normalize_event(response.json())

    def create_event(
        self,
        summary: str,
        start: str,
        end: str,
        description: str = "",
        calendar_id: str = "primary",
    ) -> Optional[Dict]:
        """Crea un nuevo evento en el calendario."""
        client = self._get_client()
        body = {
            "summary": summary,
            "description": description,
            "start": {"dateTime": start, "timeZone": "America/Argentina/Buenos_Aires"},
            "end": {"dateTime": end, "timeZone": "America/Argentina/Buenos_Aires"},
        }
        response = client.post(
            f"{CALENDAR_API_BASE}/calendars/{calendar_id}/events",
            json=body,
        )
        if response.status_code not in (200, 201):
            logger.error(f"Calendar create_event failed: {response.status_code}")
            return None
        return self._normalize_event(response.json())

    def _normalize_event(self, raw: Dict) -> Dict:
        """Normaliza un evento crudo de la API de Google Calendar."""
        start = raw.get("start", {})
        end = raw.get("end", {})
        return {
            "id": raw.get("id"),
            "summary": raw.get("summary", ""),
            "description": raw.get("description", ""),
            "start": start.get("dateTime") or start.get("date"),
            "end": end.get("dateTime") or end.get("date"),
            "location": raw.get("location"),
            "status": raw.get("status"),
            "creator": raw.get("creator", {}).get("email"),
            "html_link": raw.get("htmlLink"),
        }
