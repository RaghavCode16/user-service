import uuid
import pytest
from conftest import register_and_login, auth_header, make_admin_token


def fresh_email():
    return f"user_{uuid.uuid4()}@example.com"


# ---------------------------------------------------------------------------
# GET /user/ — list users
# ---------------------------------------------------------------------------

def test_get_users_requires_auth(client):
    res = client.get("/user/")
    assert res.status_code == 401


def test_get_users_with_auth(client):
    tokens = register_and_login(client, fresh_email())
    res = client.get("/user/", headers=auth_header(tokens["access_token"]))
    assert res.status_code == 200
    assert isinstance(res.json(), list)


# ---------------------------------------------------------------------------
# GET /user/me
# ---------------------------------------------------------------------------

def test_get_me_returns_current_user(client):
    email = fresh_email()
    tokens = register_and_login(client, email)
    res = client.get("/user/me", headers=auth_header(tokens["access_token"]))
    assert res.status_code == 200
    assert res.json()["email"] == email


def test_get_me_requires_auth(client):
    res = client.get("/user/me")
    assert res.status_code == 401


# ---------------------------------------------------------------------------
# GET /user/search
# ---------------------------------------------------------------------------

def test_search_user_by_email(client):
    email = fresh_email()
    tokens = register_and_login(client, email)
    res = client.get(
        f"/user/search?email={email}",
        headers=auth_header(tokens["access_token"])
    )
    assert res.status_code == 200
    assert any(u["email"] == email for u in res.json())


def test_search_user_requires_auth(client):
    res = client.get("/user/search?email=anyone@example.com")
    assert res.status_code == 401


# ---------------------------------------------------------------------------
# DELETE /user/{id} — requires admin role
# ---------------------------------------------------------------------------

def test_delete_user_as_admin(client, db):
    # Create user to be deleted
    target_email = fresh_email()
    reg = client.post("/auth/register", json={"email": target_email, "password": "password123"})
    assert reg.status_code == 200
    target_id = reg.json()["id"]

    admin_token = make_admin_token(db, client)

    res = client.delete(f"/user/{target_id}", headers=auth_header(admin_token))
    assert res.status_code == 200


def test_delete_user_as_regular_user_returns_403(client):
    tokens = register_and_login(client, fresh_email())
    res = client.delete("/user/1", headers=auth_header(tokens["access_token"]))
    assert res.status_code == 403


def test_delete_nonexistent_user_returns_404(client, db):
    admin_token = make_admin_token(db, client)
    res = client.delete("/user/99999", headers=auth_header(admin_token))
    assert res.status_code == 404


def test_delete_user_requires_auth(client):
    res = client.delete("/user/1")
    assert res.status_code == 401