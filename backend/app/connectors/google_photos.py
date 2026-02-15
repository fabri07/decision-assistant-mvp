"""
Google Photos Connector - Solo conector read-only.
Permite listar álbumes y fotos, obtener metadata. NO sube ni elimina.
"""
import logging
from typing import Any, Dict, List, Optional

from app.connectors.base import BaseConnector

logger = logging.getLogger(__name__)

PHOTOS_API_BASE = "https://photoslibrary.googleapis.com/v1"


class GooglePhotosConnector(BaseConnector):
    channel = "google_photos"

    def __init__(self, access_token: Optional[str] = None):
        self._access_token = access_token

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

    # =========================================================================
    # API Methods (read-only)
    # =========================================================================

    def _get_client(self):
        if not self._access_token:
            raise ValueError("Access token required - connect via OAuth first")
        from app.connectors.google_oauth import GoogleOAuthHelper
        oauth = GoogleOAuthHelper()
        return oauth.get_authenticated_client(self._access_token)

    def list_albums(self, page_size: int = 50) -> List[Dict]:
        """Lista álbumes del usuario."""
        client = self._get_client()
        params = {"pageSize": page_size}
        response = client.get(f"{PHOTOS_API_BASE}/albums", params=params)
        if response.status_code != 200:
            logger.error(f"Photos list_albums failed: {response.status_code}")
            return []

        return [
            {
                "id": a.get("id"),
                "title": a.get("title"),
                "items_count": a.get("mediaItemsCount"),
                "cover_url": a.get("coverPhotoBaseUrl"),
                "url": a.get("productUrl"),
            }
            for a in response.json().get("albums", [])
        ]

    def list_photos(self, album_id: Optional[str] = None, page_size: int = 50) -> List[Dict]:
        """Lista fotos, opcionalmente de un álbum específico."""
        client = self._get_client()

        if album_id:
            body = {"albumId": album_id, "pageSize": page_size}
            response = client.post(f"{PHOTOS_API_BASE}/mediaItems:search", json=body)
        else:
            params = {"pageSize": page_size}
            response = client.get(f"{PHOTOS_API_BASE}/mediaItems", params=params)

        if response.status_code != 200:
            logger.error(f"Photos list_photos failed: {response.status_code}")
            return []

        return [self._normalize_media_item(m) for m in response.json().get("mediaItems", [])]

    def get_photo(self, media_item_id: str) -> Optional[Dict]:
        """Obtiene metadata de una foto específica."""
        client = self._get_client()
        response = client.get(f"{PHOTOS_API_BASE}/mediaItems/{media_item_id}")
        if response.status_code != 200:
            return None
        return self._normalize_media_item(response.json())

    def _normalize_media_item(self, item: Dict) -> Dict:
        """Normaliza un media item de Google Photos."""
        metadata = item.get("mediaMetadata", {})
        return {
            "id": item.get("id"),
            "filename": item.get("filename"),
            "mime_type": item.get("mimeType"),
            "description": item.get("description"),
            "base_url": item.get("baseUrl"),
            "product_url": item.get("productUrl"),
            "width": metadata.get("width"),
            "height": metadata.get("height"),
            "creation_time": metadata.get("creationTime"),
            "camera_make": metadata.get("photo", {}).get("cameraMake") if "photo" in metadata else None,
        }
