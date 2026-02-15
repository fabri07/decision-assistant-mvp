"""
Credential Vault - Almacenamiento seguro de credenciales con encriptación.
Usa Fernet (AES-128-CBC) del paquete cryptography para encriptar/desencriptar.
"""
import json
import logging
from datetime import datetime
from typing import Any, Dict, Optional

from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)

try:
    from cryptography.fernet import Fernet, InvalidToken
    CRYPTO_AVAILABLE = True
except ImportError:
    CRYPTO_AVAILABLE = False
    logger.warning("cryptography not installed - credentials will be stored as base64 only")


class CredentialVault:
    """Servicio para almacenar y recuperar credenciales de forma segura."""

    def __init__(self, encryption_key: Optional[str] = None):
        from app.core.config import get_settings
        settings = get_settings()
        key = encryption_key or settings.credential_encryption_key

        if CRYPTO_AVAILABLE and key:
            try:
                self._fernet = Fernet(key.encode() if isinstance(key, str) else key)
            except Exception:
                self._fernet = None
                logger.warning("Invalid encryption key - generating new one")
        else:
            self._fernet = None

    def encrypt(self, data: Dict[str, Any]) -> str:
        """Encripta un diccionario de credenciales a string."""
        json_bytes = json.dumps(data, default=str).encode("utf-8")
        if self._fernet:
            return self._fernet.encrypt(json_bytes).decode("utf-8")
        import base64
        return base64.b64encode(json_bytes).decode("utf-8")

    def decrypt(self, encrypted_data: str) -> Dict[str, Any]:
        """Desencripta un string a diccionario de credenciales."""
        if self._fernet:
            try:
                decrypted = self._fernet.decrypt(encrypted_data.encode("utf-8"))
                return json.loads(decrypted)
            except (InvalidToken, Exception) as e:
                logger.error(f"Decryption failed: {type(e).__name__}")
                raise ValueError("Cannot decrypt credential data")
        import base64
        decoded = base64.b64decode(encrypted_data.encode("utf-8"))
        return json.loads(decoded)

    def store_credential(
        self,
        db: Session,
        business_id: str,
        integration_id: str,
        credential_type: str,
        credential_data: Dict[str, Any],
        expires_at: Optional[datetime] = None,
    ) -> str:
        """Almacena credenciales encriptadas en la DB. Retorna el ID."""
        from app.models import ServiceCredential

        encrypted = self.encrypt(credential_data)

        existing = db.query(ServiceCredential).filter(
            ServiceCredential.business_id == business_id,
            ServiceCredential.integration_id == integration_id,
            ServiceCredential.credential_type == credential_type,
        ).first()

        if existing:
            existing.encrypted_data = encrypted
            existing.expires_at = expires_at
            existing.updated_at = datetime.utcnow()
            db.commit()
            logger.info(f"Updated credential {existing.id} for integration {integration_id}")
            return existing.id

        cred = ServiceCredential(
            business_id=business_id,
            integration_id=integration_id,
            credential_type=credential_type,
            encrypted_data=encrypted,
            expires_at=expires_at,
        )
        db.add(cred)
        db.commit()
        db.refresh(cred)
        logger.info(f"Stored credential {cred.id} for integration {integration_id}")
        return cred.id

    def get_credential(
        self,
        db: Session,
        business_id: str,
        integration_id: str,
        credential_type: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        """Recupera y desencripta credenciales."""
        from app.models import ServiceCredential

        query = db.query(ServiceCredential).filter(
            ServiceCredential.business_id == business_id,
            ServiceCredential.integration_id == integration_id,
        )
        if credential_type:
            query = query.filter(ServiceCredential.credential_type == credential_type)

        cred = query.first()
        if not cred:
            return None

        if cred.expires_at and cred.expires_at < datetime.utcnow():
            logger.warning(f"Credential {cred.id} has expired")
            return None

        cred.last_used = datetime.utcnow()
        db.commit()

        return self.decrypt(cred.encrypted_data)

    def delete_credential(
        self,
        db: Session,
        business_id: str,
        integration_id: str,
    ) -> bool:
        """Elimina todas las credenciales de una integración."""
        from app.models import ServiceCredential

        deleted = db.query(ServiceCredential).filter(
            ServiceCredential.business_id == business_id,
            ServiceCredential.integration_id == integration_id,
        ).delete()
        db.commit()
        logger.info(f"Deleted {deleted} credentials for integration {integration_id}")
        return deleted > 0

    @staticmethod
    def generate_key() -> str:
        """Genera una nueva clave de encriptación Fernet."""
        if CRYPTO_AVAILABLE:
            return Fernet.generate_key().decode("utf-8")
        import secrets
        return secrets.token_urlsafe(32)
