"""Tests para las funciones CRUD."""
import pytest
from datetime import date


class TestUserCrud:
    """Tests para operaciones CRUD de usuarios."""

    def test_get_user_by_email(self, db_session, sample_user):
        from app.crud import get_user_by_email
        user = get_user_by_email(db_session, "test@ejemplo.com")
        assert user is not None
        assert user.id == sample_user.id

    def test_get_user_by_email_not_found(self, db_session):
        from app.crud import get_user_by_email
        user = get_user_by_email(db_session, "noexiste@test.com")
        assert user is None

    def test_get_user_by_phone(self, db_session, sample_user):
        from app.crud import get_user_by_phone
        user = get_user_by_phone(db_session, "+5491112345678")
        assert user is not None
        assert user.email == "test@ejemplo.com"

    def test_get_user_by_identifier_email(self, db_session, sample_user):
        from app.crud import get_user_by_identifier
        user = get_user_by_identifier(db_session, "test@ejemplo.com")
        assert user is not None

    def test_get_user_by_identifier_phone(self, db_session, sample_user):
        from app.crud import get_user_by_identifier
        user = get_user_by_identifier(db_session, "+5491112345678")
        assert user is not None


class TestBusinessCrud:
    """Tests para operaciones CRUD de negocios."""

    def test_get_business(self, db_session, sample_business):
        from app.crud import get_business
        business = get_business(db_session, sample_business.id)
        assert business is not None
        assert business.archetype == "kiosco"

    def test_get_business_not_found(self, db_session):
        from app.crud import get_business
        business = get_business(db_session, "nonexistent-id")
        assert business is None

    def test_get_primary_business(self, db_session, sample_user, sample_business):
        from app.crud import get_primary_business
        business = get_primary_business(db_session, sample_user.id)
        assert business is not None
        assert business.id == sample_business.id

    def test_create_business(self, db_session, sample_user):
        from app.crud import create_business
        business = create_business(
            db_session,
            owner_user_id=sample_user.id,
            archetype="panaderia",
            employees=4,
            cash_now=200000,
        )
        assert business.id is not None
        assert business.archetype == "panaderia"
        assert business.employees == 4


class TestMessageCrud:
    """Tests para operaciones CRUD de mensajes."""

    def test_create_message(self, db_session, sample_business):
        from app.crud import create_message
        msg = create_message(
            db_session,
            business_id=sample_business.id,
            channel="web",
            role="user",
            content="Hola, necesito ayuda",
        )
        assert msg.id is not None
        assert msg.content == "Hola, necesito ayuda"

    def test_create_message_with_meta(self, db_session, sample_business):
        from app.crud import create_message
        msg = create_message(
            db_session,
            business_id=sample_business.id,
            channel="web",
            role="assistant",
            content="Respuesta",
            meta={"intent": "caja"},
        )
        assert msg.meta["intent"] == "caja"


class TestDecisionCrud:
    """Tests para operaciones CRUD de decisiones."""

    def test_create_decision(self, db_session, sample_business):
        from app.crud import create_decision
        decision = create_decision(
            db_session,
            business_id=sample_business.id,
            week_start=date.today(),
            decision_code="A01_CAJA_CRITICA",
            decision_type="A",
            priority_level=1,
            impact_level="alto",
            rule="cash_now < cash_min_safe * 0.5",
            diagnosis="Tu caja está en nivel crítico",
            risk_if_no_action="No poder pagar compromisos",
            expected_benefit="Estabilizar flujo de caja",
            option_1={"label": "Reducir gastos", "detail": "Cortar gastos no esenciales"},
            option_2=None,
            do_not_do={"label": "No sacar más plata"},
            blocked_by=None,
            blocks_lower_until=None,
        )
        assert decision.id is not None
        assert decision.priority_level == 1
        assert decision.decision_type == "A"

    def test_authorize_decision(self, db_session, sample_user, sample_business):
        from app.crud import create_decision, authorize_decision
        decision = create_decision(
            db_session,
            business_id=sample_business.id,
            week_start=date.today(),
            decision_code="B01_STOCK",
            decision_type="B",
            priority_level=2,
            impact_level="medio",
            rule="stock_now < stock_min",
            diagnosis="Stock bajo",
            risk_if_no_action="Perder ventas",
            expected_benefit="Evitar quiebres",
            option_1={"label": "Reponer", "detail": "Pedir al proveedor"},
            option_2={"label": "Liquidar", "detail": "Hacer descuento"},
            do_not_do=None,
            blocked_by=None,
            blocks_lower_until=None,
        )
        auth = authorize_decision(
            db_session,
            decision_id=decision.id,
            user_id=sample_user.id,
            chosen_option="option_1",
            confirmed=True,
        )
        assert auth.id is not None
        assert auth.chosen_option == "option_1"
        assert auth.confirmed is True


class TestProductCrud:
    """Tests para operaciones CRUD de productos."""

    def test_get_active_products(self, db_session, sample_business):
        from app.crud import get_active_products
        from app.models import Product

        # Crear productos
        for i in range(3):
            p = Product(
                business_id=sample_business.id,
                name=f"Producto {i}",
                stock_now=10 + i,
                active=True,
            )
            db_session.add(p)
        db_session.commit()

        products = get_active_products(db_session, sample_business.id)
        assert len(products) == 3

    def test_get_active_products_limit(self, db_session, sample_business):
        from app.crud import get_active_products
        from app.models import Product

        for i in range(10):
            p = Product(
                business_id=sample_business.id,
                name=f"Producto {i}",
                active=True,
            )
            db_session.add(p)
        db_session.commit()

        products = get_active_products(db_session, sample_business.id, limit=3)
        assert len(products) == 3
