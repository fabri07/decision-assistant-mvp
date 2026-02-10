"""
Servicio de JWT para access tokens y refresh tokens.
"""
import secrets
import hashlib
from datetime import datetime, timedelta
from typing import Optional

import jwt

from app.core.config import get_settings

settings = get_settings()


class JWTService:
    
    @staticmethod
    def create_access_token(user_id: str, expires_minutes: Optional[int] = None) -> str:
        """
        Crea un access token JWT.
        
        Args:
            user_id: ID del usuario
            expires_minutes: Minutos hasta expiración (default: config)
            
        Returns:
            Token JWT
        """
        if expires_minutes is None:
            expires_minutes = settings.access_token_expire_minutes
        
        payload = {
            "user_id": user_id,
            "type": "access",
            "exp": datetime.utcnow() + timedelta(minutes=expires_minutes),
            "iat": datetime.utcnow(),
        }
        
        return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)
    
    @staticmethod
    def create_refresh_token() -> str:
        """
        Crea un refresh token aleatorio seguro.
        
        Returns:
            Token aleatorio de 32 bytes
        """
        return secrets.token_urlsafe(32)
    
    @staticmethod
    def hash_refresh_token(token: str) -> str:
        """
        Hashea un refresh token para almacenamiento.
        
        Args:
            token: Refresh token en texto plano
            
        Returns:
            Hash SHA-256 del token
        """
        return hashlib.sha256(token.encode()).hexdigest()
    
    @staticmethod
    def verify_access_token(token: str) -> dict:
        """
        Verifica y decodifica un access token.
        
        Args:
            token: Token JWT
            
        Returns:
            Payload del token
            
        Raises:
            Exception: Si el token es inválido o expirado
        """
        try:
            payload = jwt.decode(
                token,
                settings.jwt_secret_key,
                algorithms=[settings.jwt_algorithm]
            )
            return payload
        except jwt.ExpiredSignatureError:
            raise Exception("Token expirado")
        except jwt.InvalidTokenError:
            raise Exception("Token inválido")
    
    @staticmethod
    def get_user_id_from_token(token: str) -> Optional[str]:
        """
        Extrae el user_id de un token (sin verificar expiración).
        
        Args:
            token: Token JWT
            
        Returns:
            user_id o None si es inválido
        """
        try:
            payload = jwt.decode(
                token,
                settings.jwt_secret_key,
                algorithms=[settings.jwt_algorithm],
                options={"verify_exp": False}
            )
            return payload.get("user_id")
        except Exception:
            return None
