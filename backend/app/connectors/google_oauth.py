"""
Google OAuth2 Helper - Flujo OAuth compartido para todos los servicios Google.
Maneja authorization URL, code exchange y token refresh.
"""
import logging
from typing import Dict, List, Optional
from urllib.parse import urlencode

logger = logging.getLogger(__name__)

try:
    import httpx
    HTTPX_AVAILABLE = True
except ImportError:
    HTTPX_AVAILABLE = False

GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
GOOGLE_REVOKE_URL = "https://oauth2.googleapis.com/revoke"


class GoogleOAuthHelper:
    """Helper para manejar OAuth2 con Google APIs."""

    def __init__(self):
        from app.core.config import get_settings
        settings = get_settings()
        self.client_id = settings.google_client_id
        self.client_secret = settings.google_client_secret
        self.redirect_uri = settings.google_redirect_uri

    def get_authorize_url(self, scopes: dict, state: str = "") -> str:
        """Genera la URL de autorización OAuth2."""
        if not self.client_id:
            raise ValueError("GOOGLE_CLIENT_ID not configured")

        scope_list = scopes.get("scopes", [])
        params = {
            "client_id": self.client_id,
            "redirect_uri": self.redirect_uri,
            "response_type": "code",
            "scope": " ".join(scope_list),
            "access_type": "offline",
            "prompt": "consent",
            "state": state,
        }
        return f"{GOOGLE_AUTH_URL}?{urlencode(params)}"

    def exchange_code(self, code: str) -> Dict:
        """Intercambia authorization code por access_token + refresh_token."""
        if not HTTPX_AVAILABLE:
            raise RuntimeError("httpx not installed - run: pip install httpx")

        data = {
            "client_id": self.client_id,
            "client_secret": self.client_secret,
            "code": code,
            "grant_type": "authorization_code",
            "redirect_uri": self.redirect_uri,
        }

        response = httpx.post(GOOGLE_TOKEN_URL, data=data, timeout=30)
        if response.status_code != 200:
            logger.error(f"Token exchange failed: {response.text}")
            raise ValueError(f"OAuth token exchange failed: {response.status_code}")

        tokens = response.json()
        logger.info("Successfully exchanged OAuth code for tokens")
        return tokens

    def refresh_token(self, refresh_token: str) -> Dict:
        """Renueva el access_token usando el refresh_token."""
        if not HTTPX_AVAILABLE:
            raise RuntimeError("httpx not installed")

        data = {
            "client_id": self.client_id,
            "client_secret": self.client_secret,
            "refresh_token": refresh_token,
            "grant_type": "refresh_token",
        }

        response = httpx.post(GOOGLE_TOKEN_URL, data=data, timeout=30)
        if response.status_code != 200:
            logger.error(f"Token refresh failed: {response.text}")
            raise ValueError(f"OAuth token refresh failed: {response.status_code}")

        return response.json()

    def revoke_token(self, token: str) -> bool:
        """Revoca un token de acceso o refresh."""
        if not HTTPX_AVAILABLE:
            return False

        response = httpx.post(GOOGLE_REVOKE_URL, params={"token": token}, timeout=30)
        return response.status_code == 200

    def get_authenticated_client(self, access_token: str):
        """Retorna un httpx client con el token de acceso configurado."""
        if not HTTPX_AVAILABLE:
            raise RuntimeError("httpx not installed")

        return httpx.Client(
            headers={"Authorization": f"Bearer {access_token}"},
            timeout=30,
        )
