from functools import lru_cache
from typing import Optional

try:
    from pydantic_settings import BaseSettings, SettingsConfigDict
    
    class Settings(BaseSettings):
        model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")
        
        # App
        app_name: str = "Decision Assistant MVP"
        environment: str = "development"
        
        # Database (PostgreSQL)
        database_url: str = "postgresql://postgres:postgres@localhost:5432/asistente_operativo"
        
        # JWT
        jwt_secret_key: str = "tu-secret-key-super-seguro-cambiar-en-produccion"
        jwt_algorithm: str = "HS256"
        access_token_expire_minutes: int = 15
        refresh_token_expire_days: int = 30
        
        # External Services (opcional)
        twilio_account_sid: Optional[str] = None
        twilio_auth_token: Optional[str] = None
        twilio_phone_number: Optional[str] = None
        resend_api_key: Optional[str] = None
        
        # Security
        max_login_attempts: int = 5
        lockout_minutes: int = 30
        verification_code_expire_minutes: int = 10
        
except ImportError:
    from pydantic import BaseModel
    
    class Settings(BaseModel):
        app_name: str = "Decision Assistant MVP"
        environment: str = "development"
        database_url: str = "postgresql://postgres:postgres@localhost:5432/asistente_operativo"
        jwt_secret_key: str = "tu-secret-key-super-seguro-cambiar-en-produccion"
        jwt_algorithm: str = "HS256"
        access_token_expire_minutes: int = 15
        refresh_token_expire_days: int = 30
        twilio_account_sid: Optional[str] = None
        twilio_auth_token: Optional[str] = None
        twilio_phone_number: Optional[str] = None
        resend_api_key: Optional[str] = None
        max_login_attempts: int = 5
        lockout_minutes: int = 30
        verification_code_expire_minutes: int = 10


@lru_cache()
def get_settings() -> Settings:
    return Settings()