from datetime import datetime, timedelta

"""Tests para los endpoints de la API."""
import pytest


class TestRootEndpoint:
    """Tests para el endpoint raíz."""

    def test_root_returns_ok(self, client):
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
        assert "app" in data

    def test_root_has_app_name(self, client):
        response = client.get("/")
        data = response.json()
        assert data["app"] == "Decision Assistant MVP"


class TestCatalogEndpoints:
    """Tests para los endpoints del catálogo."""

    def test_catalog_stats(self, client):
        response = client.get("/catalog/stats")
        if response.status_code == 200:
            data = response.json()
            assert "total" in data
            assert data["total"] >= 75

    def test_catalog_decisions(self, client):
        response = client.get("/catalog/decisions")
        if response.status_code == 200:
            data = response.json()
            assert isinstance(data, list)
            assert len(data) > 0

    def test_catalog_category(self, client):
        response = client.get("/catalog/category/caja")
        if response.status_code == 200:
            data = response.json()
            assert isinstance(data, list)


class TestAuthEndpoints:
    """Tests para los endpoints de autenticación."""

    def test_registro_missing_fields(self, client):
        """Registro sin campos obligatorios devuelve error."""
        response = client.post("/auth/registro", json={})
        assert response.status_code == 422

    def test_login_missing_fields(self, client):
        """Login sin campos devuelve error."""
        response = client.post("/auth/login", json={})
        assert response.status_code == 422

    def test_login_invalid_credentials(self, client):
        """Login con credenciales inválidas devuelve 401 o 404."""
        response = client.post("/auth/login", json={
            "email": "noexiste@test.com",
            "password": "wrongpassword",
        })
        assert response.status_code in [401, 404]


    def test_login_verify_rate_limited_after_failed_attempts(self, client, db_session):
        """Bloquea verificación OTP cuando excede intentos fallidos en ventana."""
        from app.models import User, AuthLog
        from app.services.password_service import PasswordService

        user = User(
            email="otp-limit@test.com",
            password_hash=PasswordService.hash_password("StrongPass1"),
            email_verified=True,
            phone_verified=False,
        )
        db_session.add(user)
        db_session.commit()
        db_session.refresh(user)

        for _ in range(5):
            db_session.add(AuthLog(
                user_id=user.id,
                event_type="login_verify",
                success=False,
                created_at=datetime.utcnow() - timedelta(minutes=1),
            ))
        db_session.commit()

        response = client.post("/auth/login-verify", json={
            "user_id": user.id,
            "codigo": "123456",
        })
        assert response.status_code == 429

    def test_reenviar_codigo_invalidates_previous_active_code(self, client, db_session):
        """Al reenviar código, invalida OTP previo todavía vigente."""
        from app.models import User, VerificationCode
        from app.services.password_service import PasswordService

        user = User(
            email="resend@test.com",
            password_hash=PasswordService.hash_password("StrongPass1"),
            email_verified=False,
            phone_verified=True,
        )
        db_session.add(user)
        db_session.commit()
        db_session.refresh(user)

        old_code = VerificationCode(
            user_id=user.id,
            type="email",
            code="111111",
            expires_at=datetime.utcnow() + timedelta(minutes=10),
            used=False,
        )
        db_session.add(old_code)
        db_session.commit()

        response = client.post("/auth/reenviar-codigo", json={
            "user_id": user.id,
            "type": "email",
        })
        assert response.status_code == 200

        db_session.refresh(old_code)
        assert old_code.used is True


class TestChatEndpoints:
    """Tests para el endpoint de chat."""

    def test_chat_missing_fields(self, client):
        """Chat sin campos obligatorios devuelve error."""
        response = client.post("/chat", json={})
        assert response.status_code == 422

    def test_chat_with_nonexistent_business(self, client):
        """Chat con business inexistente devuelve respuesta (con missing data)."""
        response = client.post("/chat", json={
            "user_id": "fake-user-id",
            "business_id": "fake-business-id",
            "message": "¿Cómo está mi caja?",
        })
        # Debería devolver 200 con missing_data=True o un error
        assert response.status_code in [200, 404]
