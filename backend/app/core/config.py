import os
import secrets
import warnings
from functools import lru_cache
from pathlib import Path
from typing import List, Optional

# Default only used in dev/test; production MUST set JWT_SECRET_KEY env var
_JWT_DEV_DEFAULT = secrets.token_urlsafe(32)
_ENV_FILE = Path(__file__).resolve().parents[2] / ".env"

try:
    from pydantic_settings import BaseSettings, SettingsConfigDict

    class Settings(BaseSettings):
        model_config = SettingsConfigDict(env_file=_ENV_FILE, env_file_encoding="utf-8")

        # App
        app_name: str = "Decision Assistant MVP"
        environment: str = "development"
        debug: bool = False
        log_level: str = "INFO"

        # Database
        database_url: str = "sqlite:///dev.db"

        # CORS
        cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

        # JWT
        jwt_secret_key: str = _JWT_DEV_DEFAULT
        jwt_algorithm: str = "HS256"
        access_token_expire_minutes: int = 15
        refresh_token_expire_days: int = 30

        # External Services (opcional)
        twilio_account_sid: Optional[str] = None
        twilio_auth_token: Optional[str] = None
        twilio_phone_number: Optional[str] = None
        resend_api_key: Optional[str] = None

        # SMTP Email (alternativa gratuita a Resend - usar Gmail u otro)
        smtp_host: Optional[str] = None
        smtp_port: int = 587
        smtp_user: Optional[str] = None
        smtp_password: Optional[str] = None
        smtp_from: Optional[str] = None
        smtp_tls: bool = True

        # Redis (para Celery)
        redis_url: str = "redis://localhost:6379/0"

        # Security
        max_login_attempts: int = 5
        lockout_minutes: int = 30
        verification_code_expire_minutes: int = 10
        verification_max_attempts: int = 5
        verification_attempt_window_minutes: int = 15

        # Credential Vault
        credential_encryption_key: Optional[str] = None

        # Google OAuth
        google_client_id: Optional[str] = None
        google_client_secret: Optional[str] = None
        google_redirect_uri: str = "http://localhost:8000/integrations/google/callback"

        # Claude by Excel (API/MCP)
        claude_excel_api_url: Optional[str] = None
        claude_excel_api_key: Optional[str] = None

        # OpenAI (Chat + Whisper)
        openai_api_key: Optional[str] = None
        openai_model: str = "gpt-4o-mini"
        openai_max_tokens: int = 1024
        openai_timeout: int = 12

        # Schema
        auto_create_schema: bool = False

        @property
        def cors_origins_list(self) -> List[str]:
            return [origin.strip() for origin in self.cors_origins.split(",")]

        @property
        def is_production(self) -> bool:
            return self.environment == "production"

        def validate_production(self) -> None:
            """Fail fast if critical secrets are missing in production."""
            if self.is_production and (
                not self.jwt_secret_key or self.jwt_secret_key == _JWT_DEV_DEFAULT
            ):
                raise RuntimeError(
                    "JWT_SECRET_KEY env var is required in production. "
                    "Set it to a stable, random secret."
                )
            if not self.is_production and self.jwt_secret_key == _JWT_DEV_DEFAULT:
                warnings.warn(
                    "JWT_SECRET_KEY not set - using random default. "
                    "Tokens will be invalidated on restart.",
                    stacklevel=2,
                )

except ImportError:
    from pydantic import BaseModel

    class Settings(BaseModel):
        app_name: str = "Decision Assistant MVP"
        environment: str = "development"
        debug: bool = False
        log_level: str = "INFO"
        database_url: str = "sqlite:///dev.db"
        cors_origins: str = "http://localhost:5173"
        jwt_secret_key: str = _JWT_DEV_DEFAULT
        jwt_algorithm: str = "HS256"
        access_token_expire_minutes: int = 15
        refresh_token_expire_days: int = 30
        twilio_account_sid: Optional[str] = None
        twilio_auth_token: Optional[str] = None
        twilio_phone_number: Optional[str] = None
        resend_api_key: Optional[str] = None
        smtp_host: Optional[str] = None
        smtp_port: int = 587
        smtp_user: Optional[str] = None
        smtp_password: Optional[str] = None
        smtp_from: Optional[str] = None
        smtp_tls: bool = True
        redis_url: str = "redis://localhost:6379/0"
        max_login_attempts: int = 5
        lockout_minutes: int = 30
        verification_code_expire_minutes: int = 10
        verification_max_attempts: int = 5
        verification_attempt_window_minutes: int = 15
        credential_encryption_key: Optional[str] = None
        google_client_id: Optional[str] = None
        google_client_secret: Optional[str] = None
        google_redirect_uri: str = "http://localhost:8000/integrations/google/callback"
        claude_excel_api_url: Optional[str] = None
        claude_excel_api_key: Optional[str] = None
        openai_api_key: Optional[str] = None
        openai_model: str = "gpt-4o-mini"
        openai_max_tokens: int = 1024
        openai_timeout: int = 12
        auto_create_schema: bool = False

        @property
        def cors_origins_list(self) -> List[str]:
            return [origin.strip() for origin in self.cors_origins.split(",")]

        @property
        def is_production(self) -> bool:
            return self.environment == "production"

        def validate_production(self) -> None:
            if self.is_production and (
                not self.jwt_secret_key or self.jwt_secret_key == _JWT_DEV_DEFAULT
            ):
                raise RuntimeError(
                    "JWT_SECRET_KEY env var is required in production. "
                    "Set it to a stable, random secret."
                )
            if not self.is_production and self.jwt_secret_key == _JWT_DEV_DEFAULT:
                warnings.warn(
                    "JWT_SECRET_KEY not set - using random default. "
                    "Tokens will be invalidated on restart.",
                    stacklevel=2,
                )


@lru_cache()
def get_settings() -> Settings:
    s = Settings()
    s.validate_production()
    return s
