import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from unittest.mock import patch, MagicMock

# Must be set BEFORE importing app.main so limiter.enabled = False takes effect at init time
import app.core.config as config
config.TESTING = True

from app.main import app
from app.db.base import Base
from app.db.session import get_db
from app.core.security import create_access_token


SQLALCHEMY_DATABASE_URL = "sqlite+pysqlite:///:memory:"
engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool
)

TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(scope="session", autouse=True)
def setup_db():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def db():
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture(scope="function")
def client(db):
    def override_get_db():
        yield db

    app.dependency_overrides[get_db] = override_get_db
    return TestClient(app)


@pytest.fixture(autouse=True)
def mock_redis():
    """
    Patch the redis_client module-level object used everywhere.
    Yields the MagicMock so individual tests can configure return values.
    """
    mock = MagicMock()
    mock.get.return_value = None  # default: no cached value
    mock.scan_iter.return_value = []  # default: no keys to iterate
    with patch("app.core.redis_client.redis_client", mock), \
         patch("app.services.user_service.redis_client", mock), \
         patch("app.api.auth.redis_client", mock):
        yield mock


# ---------------------------------------------------------------------------
# Shared helpers (imported by test files)
# ---------------------------------------------------------------------------

def register_and_login(client, email, password="password123"):
    """Register a user and return the full login response JSON."""
    client.post("/auth/register", json={"email": email, "password": password})
    res = client.post("/auth/login", data={"username": email, "password": password})
    assert res.status_code == 200, f"Login failed: {res.text}"
    return res.json()


def auth_header(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def make_admin_token(db_session, client) -> str:
    """
    Register a fresh admin user in the DB (by directly setting role), 
    then return a valid access token for that admin.
    """
    import uuid
    from app.models.user import User
    from app.core.security import hash_password

    email = f"admin_{uuid.uuid4()}@example.com"
    user = User(email=email, password=hash_password("adminpass"), role="admin")
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    token = create_access_token({"sub": str(user.id), "role": "admin"})
    return token