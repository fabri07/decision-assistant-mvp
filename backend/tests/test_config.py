"""Tests para la configuración de la aplicación."""
import os
import pytest


class TestSettings:
    """Tests para Settings."""

    def test_default_settings_load(self):
        """Settings carga con valores por defecto."""
        from app.core.config import Settings
        settings = Settings()
        assert settings.app_name == "Decision Assistant MVP"
        assert settings.environment == "development"

    def test_cors_origins_list_single(self):
        """cors_origins_list parsea un solo origen."""
        from app.core.config import Settings
        settings = Settings()
        settings.cors_origins = "http://localhost:5173"
        assert settings.cors_origins_list == ["http://localhost:5173"]

    def test_cors_origins_list_multiple(self):
        """cors_origins_list parsea múltiples orígenes."""
        from app.core.config import Settings
        settings = Settings()
        settings.cors_origins = "http://localhost:5173,http://localhost:3000"
        origins = settings.cors_origins_list
        assert "http://localhost:5173" in origins
        assert "http://localhost:3000" in origins

    def test_is_production_false_by_default(self):
        """is_production es False en development."""
        from app.core.config import Settings
        settings = Settings()
        assert settings.is_production is False

    def test_is_production_true(self):
        """is_production es True cuando environment=production."""
        from app.core.config import Settings
        settings = Settings()
        settings.environment = "production"
        assert settings.is_production is True

    def test_jwt_secret_key_generated(self):
        """jwt_secret_key se genera automáticamente si no se provee."""
        from app.core.config import Settings
        settings = Settings()
        assert len(settings.jwt_secret_key) > 0

    def test_default_database_url_is_sqlite(self):
        """La URL de DB por defecto es SQLite."""
        from app.core.config import Settings
        settings = Settings()
        assert "sqlite" in settings.database_url
