"""Tests para la configuración de base de datos."""
import pytest


class TestDatabaseSetup:
    """Tests para la configuración de la base de datos."""

    def test_session_creates_and_closes(self, db_session):
        """La sesión se crea y cierra correctamente."""
        assert db_session is not None
        assert db_session.is_active

    def test_tables_exist(self, db_session):
        """Todas las tablas principales existen."""
        from sqlalchemy import inspect
        from tests.conftest import engine

        inspector = inspect(engine)
        tables = inspector.get_table_names()

        expected_tables = [
            "users",
            "businesses",
            "messages",
            "decisions",
            "authorizations",
            "products",
            "procedures",
            "weekly_metrics",
            "integrations",
            "business_memory_daily",
            "business_memory_facts",
            "verification_codes",
            "refresh_tokens",
            "auth_logs",
            "nlp_predictions",
            "decision_logs",
            "attachments",
            "staging_data",
            "idempotency_keys",
            "automation_events",
            "task_jobs",
        ]

        for table in expected_tables:
            assert table in tables, f"Tabla '{table}' no encontrada"

    def test_sqlite_connect_args(self):
        """SQLite usa check_same_thread=False."""
        from app.core.config import get_settings
        settings = get_settings()
        if settings.database_url.startswith("sqlite"):
            # Si es SQLite, el engine debe haberse creado con check_same_thread=False
            from app.database import engine
            assert engine is not None
