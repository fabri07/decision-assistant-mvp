"""
Google Docs Connector - Solo conector, sin procesador.
Permite listar, leer y crear documentos via Google Docs API.
"""
import logging
from typing import Any, Dict, List, Optional

from app.connectors.base import BaseConnector

logger = logging.getLogger(__name__)

DOCS_API_BASE = "https://docs.googleapis.com/v1"
DRIVE_API_BASE = "https://www.googleapis.com/drive/v3"


class GoogleDocsConnector(BaseConnector):
    channel = "google_docs"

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
            "text": event.get("title", ""),
            "attachments": event.get("documents", []),
            "timestamp": event.get("timestamp"),
        }

    # =========================================================================
    # API Methods
    # =========================================================================

    def _get_client(self):
        if not self._access_token:
            raise ValueError("Access token required - connect via OAuth first")
        from app.connectors.google_oauth import GoogleOAuthHelper
        oauth = GoogleOAuthHelper()
        return oauth.get_authenticated_client(self._access_token)

    def list_documents(self, max_results: int = 50) -> List[Dict]:
        """Lista documentos de Google Docs via Drive API."""
        client = self._get_client()
        params = {
            "q": "mimeType='application/vnd.google-apps.document'",
            "pageSize": max_results,
            "fields": "files(id,name,modifiedTime,createdTime,webViewLink)",
            "orderBy": "modifiedTime desc",
        }
        response = client.get(f"{DRIVE_API_BASE}/files", params=params)
        if response.status_code != 200:
            logger.error(f"Docs list failed: {response.status_code}")
            return []

        return [
            {
                "id": f.get("id"),
                "name": f.get("name"),
                "modified_at": f.get("modifiedTime"),
                "created_at": f.get("createdTime"),
                "url": f.get("webViewLink"),
            }
            for f in response.json().get("files", [])
        ]

    def get_document(self, document_id: str) -> Optional[Dict]:
        """Lee el contenido de un documento."""
        client = self._get_client()
        response = client.get(f"{DOCS_API_BASE}/documents/{document_id}")
        if response.status_code != 200:
            logger.error(f"Docs get failed: {response.status_code}")
            return None

        doc = response.json()
        text_content = self._extract_text(doc)
        return {
            "id": doc.get("documentId"),
            "title": doc.get("title"),
            "text": text_content,
            "revision_id": doc.get("revisionId"),
        }

    def create_document(self, title: str, content: str = "") -> Optional[Dict]:
        """Crea un nuevo documento."""
        client = self._get_client()
        body = {"title": title}
        response = client.post(f"{DOCS_API_BASE}/documents", json=body)
        if response.status_code not in (200, 201):
            logger.error(f"Docs create failed: {response.status_code}")
            return None

        doc = response.json()
        doc_id = doc.get("documentId")

        if content:
            update_body = {
                "requests": [{
                    "insertText": {
                        "location": {"index": 1},
                        "text": content,
                    }
                }]
            }
            client.post(f"{DOCS_API_BASE}/documents/{doc_id}:batchUpdate", json=update_body)

        return {
            "id": doc_id,
            "title": doc.get("title"),
            "url": f"https://docs.google.com/document/d/{doc_id}/edit",
        }

    def _extract_text(self, doc: Dict) -> str:
        """Extrae texto plano del cuerpo de un documento."""
        body = doc.get("body", {})
        content = body.get("content", [])
        text_parts = []
        for element in content:
            paragraph = element.get("paragraph")
            if paragraph:
                for pe in paragraph.get("elements", []):
                    text_run = pe.get("textRun")
                    if text_run:
                        text_parts.append(text_run.get("content", ""))
        return "".join(text_parts)
