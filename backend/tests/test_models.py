"""Tests para los modelos ORM."""
import pytest
from datetime import date, datetime


class TestUserModel:
    """Tests para el modelo User."""

    def test_create_user(self, db_session):
        from app.models import User
        user = User(
            email="nuevo@test.com",
            password_hash="hashed_password",
            name="Nuevo Usuario",
        )
        db_session.add(user)
        db_session.commit()
        db_session.refresh(user)

        assert user.id is not None
        assert len(user.id) == 36  # UUID format
        assert user.email == "nuevo@test.com"
        assert user.failed_login_attempts == 0
        assert user.email_verified is False

    def test_user_uuid_generation(self, db_session):
        """Cada usuario tiene un UUID único."""
        from app.models import User
        user1 = User(email="u1@test.com", password_hash="h1")
        user2 = User(email="u2@test.com", password_hash="h2")
        db_session.add_all([user1, user2])
        db_session.commit()

        assert user1.id != user2.id

    def test_user_business_relationship(self, db_session, sample_user):
        """User tiene relación con Business."""
        from app.models import Business
        business = Business(
            owner_user_id=sample_user.id,
            archetype="almacen",
        )
        db_session.add(business)
        db_session.commit()
        db_session.refresh(sample_user)

        assert len(sample_user.businesses) == 1
        assert sample_user.businesses[0].archetype == "almacen"


class TestBusinessModel:
    """Tests para el modelo Business."""

    def test_create_business(self, db_session, sample_user):
        from app.models import Business
        business = Business(
            owner_user_id=sample_user.id,
            archetype="verduleria",
            employees=3,
            cash_now=100000,
            cash_min_safe=50000,
            sales_daily_avg=20000,
        )
        db_session.add(business)
        db_session.commit()
        db_session.refresh(business)

        assert business.id is not None
        assert business.archetype == "verduleria"
        assert business.employees == 3
        assert float(business.cash_now) == 100000

    def test_business_default_values(self, db_session, sample_user):
        from app.models import Business
        business = Business(
            owner_user_id=sample_user.id,
            archetype="kiosco",
        )
        db_session.add(business)
        db_session.commit()

        assert business.employees == 1
        assert business.onboarding_step == 0
        assert business.onboarding_completed is False


class TestDecisionModel:
    """Tests para el modelo Decision."""

    def test_create_decision(self, db_session, sample_business):
        from app.models import Decision
        decision = Decision(
            business_id=sample_business.id,
            decision_code="A01_CAJA",
            decision_type="A",
            priority_level=1,
            impact_level="alto",
            rule="cash_now < cash_min_safe * 0.5",
            diagnosis="Caja crítica",
        )
        db_session.add(decision)
        db_session.commit()
        db_session.refresh(decision)

        assert decision.id is not None
        assert decision.decision_code == "A01_CAJA"
        assert decision.priority_level == 1

    def test_decision_authorization_relationship(self, db_session, sample_user, sample_business):
        from app.models import Decision, Authorization
        decision = Decision(
            business_id=sample_business.id,
            decision_code="B01_STOCK",
            decision_type="B",
            priority_level=2,
            impact_level="medio",
            rule="stock_now < stock_min",
            diagnosis="Stock bajo",
        )
        db_session.add(decision)
        db_session.commit()

        auth = Authorization(
            decision_id=decision.id,
            user_id=sample_user.id,
            chosen_option="option_1",
        )
        db_session.add(auth)
        db_session.commit()
        db_session.refresh(decision)

        assert len(decision.authorizations) == 1
        assert decision.authorizations[0].chosen_option == "option_1"


class TestMessageModel:
    """Tests para el modelo Message."""

    def test_create_message(self, db_session, sample_business):
        from app.models import Message
        msg = Message(
            business_id=sample_business.id,
            channel="web",
            role="user",
            content="¿Cómo está mi caja?",
        )
        db_session.add(msg)
        db_session.commit()

        assert msg.id is not None
        assert msg.content == "¿Cómo está mi caja?"
        assert msg.channel == "web"
        assert msg.role == "user"

    def test_message_with_meta(self, db_session, sample_business):
        from app.models import Message
        msg = Message(
            business_id=sample_business.id,
            channel="whatsapp",
            role="assistant",
            content="Tu caja está en $50.000",
            meta={"decision_code": "A01_CAJA"},
        )
        db_session.add(msg)
        db_session.commit()
        db_session.refresh(msg)

        assert msg.meta["decision_code"] == "A01_CAJA"


class TestProductModel:
    """Tests para el modelo Product."""

    def test_create_product(self, db_session, sample_business):
        from app.models import Product
        product = Product(
            business_id=sample_business.id,
            name="Coca-Cola 500ml",
            stock_now=50,
            stock_min=10,
            unit_cost=500,
            unit_price=800,
        )
        db_session.add(product)
        db_session.commit()

        assert product.id is not None
        assert product.name == "Coca-Cola 500ml"
        assert product.active is True
