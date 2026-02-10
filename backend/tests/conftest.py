"""
Fixtures compartidas para tests.
Provee una base de datos SQLite en memoria y un cliente de test para la API.
"""
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base, get_db
from app.main import app


# Base de datos en memoria para tests
TEST_DATABASE_URL = "sqlite:///test.db"

engine = create_engine(TEST_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(autouse=True)
def setup_database():
    """Crea las tablas antes de cada test y las elimina después."""
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def db_session():
    """Provee una sesión de base de datos para tests."""
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def client(db_session):
    """Provee un cliente HTTP de test con la DB override."""
    try:
        from fastapi.testclient import TestClient
    except ImportError:
        from httpx import Client

        def override_get_db():
            yield db_session

        app.dependency_overrides[get_db] = override_get_db
        # Fallback if TestClient not available
        pytest.skip("TestClient not available")

    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture
def sample_user(db_session):
    """Crea un usuario de ejemplo en la DB."""
    from app.models import User
    user = User(
        email="test@ejemplo.com",
        password_hash="$2b$12$fakehashfortest000000000000000000000000000000",
        phone="+5491112345678",
        name="Test User",
        email_verified=True,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


@pytest.fixture
def sample_business(db_session, sample_user):
    """Crea un negocio de ejemplo en la DB."""
    from app.models import Business
    business = Business(
        owner_user_id=sample_user.id,
        archetype="kiosco",
        employees=2,
        sales_daily_avg=15000,
        rent_month=80000,
        utilities_month=20000,
        cash_now=50000,
        cash_min_safe=100000,
    )
    db_session.add(business)
    db_session.commit()
    db_session.refresh(business)
    return business
