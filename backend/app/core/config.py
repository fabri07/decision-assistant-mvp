import secrets
from functools import lru_cache
from typing import List, Optional

try:
    from pydantic_settings import BaseSettings, SettingsConfigDict

    class Settings(BaseSettings):
        model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

        # App
        app_name: str = "Decision Assistant MVP"
        environment: str = "development"
        debug: bool = False
        log_level: str = "INFO"

        # Database
        database_url: str = "sqlite:///dev.db"

        # CORS
        cors_origins: str = "http://localhost:5173"

        # JWT
        jwt_secret_key: str = secrets.token_urlsafe(32)
        jwt_algorithm: str = "HS256"
        access_token_expire_minutes: int = 15
        refresh_token_expire_days: int = 30

        # External Services (opcional)
        twilio_account_sid: Optional[str] = None
        twilio_auth_token: Optional[str] = None
        twilio_phone_number: Optional[str] = None
        resend_api_key: Optional[str] = None

        # Redis (para Celery)
        redis_url: str = "redis://localhost:6379/0"

        # Security
        max_login_attempts: int = 5
        lockout_minutes: int = 30
        verification_code_expire_minutes: int = 10

        # Credential Vault
        credential_encryption_key: Optional[str] = None

        # Google OAuth
        google_client_id: Optional[str] = None
        google_client_secret: Optional[str] = None
        google_redirect_uri: str = "http://localhost:8000/integrations/google/callback"

        # Claude by Excel (API/MCP)
        claude_excel_api_url: Optional[str] = None
        claude_excel_api_key: Optional[str] = None

        # OpenAI Whisper (Speech-to-Text)
        openai_api_key: Optional[str] = None

        @property
        def cors_origins_list(self) -> List[str]:
            return [origin.strip() for origin in self.cors_origins.split(",")]

        @property
        def is_production(self) -> bool:
            return self.environment == "production"

except ImportError:
    from pydantic import BaseModel

    class Settings(BaseModel):
        app_name: str = "Decision Assistant MVP"
        environment: str = "development"
        debug: bool = False
        log_level: str = "INFO"
        database_url: str = "sqlite:///dev.db"
        cors_origins: str = "http://localhost:5173"
        jwt_secret_key: str = secrets.token_urlsafe(32)
        jwt_algorithm: str = "HS256"
        access_token_expire_minutes: int = 15
        refresh_token_expire_days: int = 30
        twilio_account_sid: Optional[str] = None
        twilio_auth_token: Optional[str] = None
        twilio_phone_number: Optional[str] = None
        resend_api_key: Optional[str] = None
        redis_url: str = "redis://localhost:6379/0"
        max_login_attempts: int = 5
        lockout_minutes: int = 30
        verification_code_expire_minutes: int = 10
        credential_encryption_key: Optional[str] = None
        google_client_id: Optional[str] = None
        google_client_secret: Optional[str] = None
        google_redirect_uri: str = "http://localhost:8000/integrations/google/callback"
        claude_excel_api_url: Optional[str] = None
        claude_excel_api_key: Optional[str] = None
        openai_api_key: Optional[str] = None

        @property
        def cors_origins_list(self) -> List[str]:
            return [origin.strip() for origin in self.cors_origins.split(",")]

        @property
        def is_production(self) -> bool:
            return self.environment == "production"


@lru_cache()
def get_settings() -> Settings:
    return Settings()
