import uuid
import pytest
from app.core.limiter import limiter
from app.core.security import hash_token


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def register_user(client, email, password="password123"):
    return client.post("/auth/register", json={"email": email, "password": password})


def login_user(client, email, password="password123"):
    return client.post("/auth/login", data={"username": email, "password": password})


def fresh_email():
    return f"user_{uuid.uuid4()}@example.com"


# ---------------------------------------------------------------------------
# Registration
# ---------------------------------------------------------------------------

def test_register_returns_id_and_email(client):
    res = register_user(client, "newuser@example.com")
    assert res.status_code == 200
    data = res.json()
    assert "id" in data
    assert data["email"] == "newuser@example.com"


def test_register_duplicate_returns_400(client):
    email = "dup@example.com"
    register_user(client, email)
    res = register_user(client, email)
    assert res.status_code == 400


# ---------------------------------------------------------------------------
# Login
# ---------------------------------------------------------------------------

def test_login_returns_tokens(client):
    email = "logintest@example.com"
    register_user(client, email)

    res = login_user(client, email)
    assert res.status_code == 200

    data = res.json()
    assert "access_token" in data
    assert "refresh_token" in data
    assert data["token_type"] == "bearer"


def test_login_invalid_password_returns_400(client):
    email = "badpass@example.com"
    register_user(client, email)
    res = login_user(client, email, "wrongpassword")
    assert res.status_code == 400


def test_login_unknown_user_returns_400(client):
    res = login_user(client, "nobody@example.com")
    assert res.status_code == 400


# ---------------------------------------------------------------------------
# Refresh token
# ---------------------------------------------------------------------------

def test_refresh_token_returns_new_tokens(client, mock_redis):
    email = fresh_email()
    register_user(client, email)
    tokens = login_user(client, email).json()
    refresh_token = tokens["refresh_token"]

    # Simulate Redis returning the stored hash for the valid token
    mock_redis.get.return_value = hash_token(refresh_token)

    res = client.post("/auth/refresh", json={"refresh_token": refresh_token})
    assert res.status_code == 200, res.text
    data = res.json()
    assert "access_token" in data
    assert "refresh_token" in data

    # Verify rotation: old token deleted, new hash stored
    mock_redis.delete.assert_called()
    mock_redis.setex.assert_called()
    # TODO: app should include `jti` (UUID) in refresh token payload so rotation
    # produces a provably different token even within the same second.


def test_refresh_token_reuse_detected(client, mock_redis):
    """If the stored hash doesn't match the incoming token, it's a reuse → 401."""
    email = fresh_email()
    register_user(client, email)
    tokens = login_user(client, email).json()
    refresh_token = tokens["refresh_token"]

    mock_redis.get.return_value = "completely_different_hash"

    res = client.post("/auth/refresh", json={"refresh_token": refresh_token})
    assert res.status_code == 401
    assert "reuse" in res.json()["detail"].lower()


def test_refresh_token_invalid_jwt(client):
    res = client.post("/auth/refresh", json={"refresh_token": "not.a.jwt"})
    assert res.status_code == 401


def test_refresh_token_wrong_type_rejected(client):
    """An access token (type=access) must not be accepted as a refresh token."""
    email = fresh_email()
    register_user(client, email)
    access_token = login_user(client, email).json()["access_token"]

    res = client.post("/auth/refresh", json={"refresh_token": access_token})
    assert res.status_code == 401


# ---------------------------------------------------------------------------
# Logout
# ---------------------------------------------------------------------------

def test_logout_succeeds(client, mock_redis):
    email = fresh_email()
    register_user(client, email)
    access_token = login_user(client, email).json()["access_token"]

    res = client.post(
        "/auth/logout",
        headers={"Authorization": f"Bearer {access_token}"}
    )
    assert res.status_code == 200
    assert res.json()["message"] == "Logged out"
    mock_redis.delete.assert_called()


def test_logout_requires_auth(client):
    res = client.post("/auth/logout")
    assert res.status_code == 401


# ---------------------------------------------------------------------------
# Rate limiting (limiter explicitly enabled for this test only)
# ---------------------------------------------------------------------------

def test_rate_limit_login(client):
    email = "limit@test.com"
    register_user(client, email)

    limiter.enabled = True
    try:
        last_response = None
        for i in range(6):
            last_response = login_user(client, email)
        assert last_response.status_code == 429
    finally:
        limiter.enabled = False