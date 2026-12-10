"""
Integration tests for user register / login.
Exercises FastAPI + DB (SQLite locally, Postgres in GitHub Actions).
"""

import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from app.database import Base, get_db
from main import app


def _database_url() -> str:
    return os.getenv("DATABASE_URL", "sqlite:///./integration_test.db")


@pytest.fixture(scope="module")
def integration_engine():
    url = _database_url()
    connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
    engine = create_engine(url, connect_args=connect_args)
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield engine
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


@pytest.fixture()
def integration_client(integration_engine):
    TestingSessionLocal = sessionmaker(
        autocommit=False, autoflush=False, bind=integration_engine
    )

    with integration_engine.begin() as conn:
        for table in reversed(Base.metadata.sorted_tables):
            conn.execute(table.delete())

    def _override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()


@pytest.mark.integration
def test_register_user_success(integration_client):
    resp = integration_client.post(
        "/register",
        json={
            "username": "integ_alice",
            "email": "integ_alice@example.com",
            "password": "password123",
        },
    )
    assert resp.status_code == 201
    data = resp.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"
    assert data["user"]["username"] == "integ_alice"
    assert data["user"]["email"] == "integ_alice@example.com"
    assert "password" not in data["user"]
    assert "password_hash" not in data["user"]


@pytest.mark.integration
def test_register_email_only_derives_username(integration_client):
    resp = integration_client.post(
        "/register",
        json={"email": "derived_user@example.com", "password": "password123"},
    )
    assert resp.status_code == 201
    assert resp.json()["user"]["username"] == "derived_user"


@pytest.mark.integration
def test_register_duplicate_username(integration_client):
    payload = {
        "username": "dup_user",
        "email": "first@example.com",
        "password": "password123",
    }
    assert integration_client.post("/register", json=payload).status_code == 201

    dup = {
        "username": "dup_user",
        "email": "second@example.com",
        "password": "password123",
    }
    resp = integration_client.post("/register", json=dup)
    assert resp.status_code == 409
    assert "username" in resp.json()["error"].lower()


@pytest.mark.integration
def test_register_duplicate_email(integration_client):
    payload = {
        "username": "user_one",
        "email": "shared@example.com",
        "password": "password123",
    }
    assert integration_client.post("/register", json=payload).status_code == 201

    dup = {
        "username": "user_two",
        "email": "shared@example.com",
        "password": "password123",
    }
    resp = integration_client.post("/register", json=dup)
    assert resp.status_code == 409
    assert "email" in resp.json()["error"].lower()


@pytest.mark.integration
def test_register_invalid_email_rejected(integration_client):
    resp = integration_client.post(
        "/register",
        json={
            "username": "bad_email_user",
            "email": "not-valid-email",
            "password": "password123",
        },
    )
    assert resp.status_code == 422


@pytest.mark.integration
def test_register_short_password_rejected(integration_client):
    resp = integration_client.post(
        "/register",
        json={
            "username": "short_pw",
            "email": "short_pw@example.com",
            "password": "abc",
        },
    )
    assert resp.status_code == 422


@pytest.mark.integration
def test_login_success_returns_token(integration_client):
    integration_client.post(
        "/register",
        json={
            "username": "loginme",
            "email": "loginme@example.com",
            "password": "CorrectPass1",
        },
    )
    resp = integration_client.post(
        "/login",
        json={"email": "loginme@example.com", "password": "CorrectPass1"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"
    assert data["user"]["username"] == "loginme"
    assert "password" not in data["user"]


@pytest.mark.integration
def test_login_wrong_password(integration_client):
    integration_client.post(
        "/register",
        json={
            "username": "wrongpw",
            "email": "wrongpw@example.com",
            "password": "CorrectPass1",
        },
    )
    resp = integration_client.post(
        "/login",
        json={"email": "wrongpw@example.com", "password": "WrongPass99"},
    )
    assert resp.status_code == 401


@pytest.mark.integration
def test_login_unknown_user(integration_client):
    resp = integration_client.post(
        "/login",
        json={"email": "ghost@example.com", "password": "password123"},
    )
    assert resp.status_code == 401


@pytest.mark.integration
def test_me_endpoint_with_token(integration_client):
    integration_client.post(
        "/register",
        json={
            "username": "metest",
            "email": "metest@example.com",
            "password": "password123",
        },
    )
    login = integration_client.post(
        "/login",
        json={"email": "metest@example.com", "password": "password123"},
    )
    token = login.json()["access_token"]
    me = integration_client.get(
        "/users/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert me.status_code == 200
    assert me.json()["username"] == "metest"


@pytest.mark.integration
def test_me_without_token_fails(integration_client):
    resp = integration_client.get("/users/me")
    assert resp.status_code == 401


@pytest.mark.integration
def test_password_hashed_in_db(integration_client, integration_engine):
    plain = "PlaintextSecret9"
    integration_client.post(
        "/register",
        json={
            "username": "hashcheck",
            "email": "hashcheck@example.com",
            "password": plain,
        },
    )

    with integration_engine.connect() as conn:
        row = conn.execute(
            text("SELECT password_hash FROM users WHERE username = :u"),
            {"u": "hashcheck"},
        ).fetchone()

    assert row is not None
    assert row[0] != plain
    assert row[0].startswith("$2")


@pytest.mark.integration
def test_register_and_login_pages_render(integration_client):
    reg = integration_client.get("/register")
    assert reg.status_code == 200
    assert "register-form" in reg.text

    login = integration_client.get("/login")
    assert login.status_code == 200
    assert "login-form" in login.text
