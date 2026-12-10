"""
Integration tests for calculation BREAD endpoints.
"""

import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base, get_db
from main import app


def _database_url() -> str:
    return os.getenv("DATABASE_URL", "sqlite:///./integration_calc_test.db")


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


@pytest.fixture()
def authed(integration_client):
    """Register + login, return (client, headers)."""
    integration_client.post(
        "/register",
        json={
            "username": "calcuser",
            "email": "calcuser@example.com",
            "password": "password123",
        },
    )
    login = integration_client.post(
        "/login",
        json={"email": "calcuser@example.com", "password": "password123"},
    )
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    return integration_client, headers


@pytest.mark.integration
def test_create_and_browse_calculation(authed):
    client, headers = authed
    created = client.post(
        "/calculations",
        headers=headers,
        json={"operation": "add", "a": 10, "b": 5},
    )
    assert created.status_code == 201
    body = created.json()
    assert body["operation"] == "add"
    assert body["a"] == 10
    assert body["b"] == 5
    assert body["result"] == 15
    assert "id" in body
    assert "user_id" in body

    listing = client.get("/calculations", headers=headers)
    assert listing.status_code == 200
    assert any(c["id"] == body["id"] for c in listing.json())


@pytest.mark.integration
def test_read_calculation(authed):
    client, headers = authed
    created = client.post(
        "/calculations",
        headers=headers,
        json={"operation": "multiply", "a": 3, "b": 4},
    )
    calc_id = created.json()["id"]

    got = client.get(f"/calculations/{calc_id}", headers=headers)
    assert got.status_code == 200
    assert got.json()["result"] == 12


@pytest.mark.integration
def test_update_calculation_put(authed):
    client, headers = authed
    created = client.post(
        "/calculations",
        headers=headers,
        json={"operation": "subtract", "a": 20, "b": 5},
    )
    calc_id = created.json()["id"]
    assert created.json()["result"] == 15

    updated = client.put(
        f"/calculations/{calc_id}",
        headers=headers,
        json={"operation": "divide", "a": 20, "b": 4},
    )
    assert updated.status_code == 200
    data = updated.json()
    assert data["operation"] == "divide"
    assert data["result"] == 5


@pytest.mark.integration
def test_patch_calculation_partial(authed):
    client, headers = authed
    created = client.post(
        "/calculations",
        headers=headers,
        json={"operation": "add", "a": 1, "b": 1},
    )
    calc_id = created.json()["id"]

    patched = client.patch(
        f"/calculations/{calc_id}",
        headers=headers,
        json={"b": 9},
    )
    assert patched.status_code == 200
    assert patched.json()["a"] == 1
    assert patched.json()["b"] == 9
    assert patched.json()["result"] == 10


@pytest.mark.integration
def test_delete_calculation(authed):
    client, headers = authed
    created = client.post(
        "/calculations",
        headers=headers,
        json={"operation": "add", "a": 2, "b": 2},
    )
    calc_id = created.json()["id"]

    deleted = client.delete(f"/calculations/{calc_id}", headers=headers)
    assert deleted.status_code == 204

    missing = client.get(f"/calculations/{calc_id}", headers=headers)
    assert missing.status_code == 404


@pytest.mark.integration
def test_divide_by_zero_returns_400(authed):
    client, headers = authed
    resp = client.post(
        "/calculations",
        headers=headers,
        json={"operation": "divide", "a": 10, "b": 0},
    )
    assert resp.status_code == 400
    assert "zero" in resp.json()["error"].lower()


@pytest.mark.integration
def test_invalid_operation_rejected(authed):
    client, headers = authed
    resp = client.post(
        "/calculations",
        headers=headers,
        json={"operation": "modulo", "a": 10, "b": 3},
    )
    assert resp.status_code == 422


@pytest.mark.integration
def test_unauthenticated_create_fails(integration_client):
    resp = integration_client.post(
        "/calculations",
        json={"operation": "add", "a": 1, "b": 2},
    )
    assert resp.status_code == 401


@pytest.mark.integration
def test_read_missing_calculation_404(authed):
    client, headers = authed
    resp = client.get("/calculations/999999", headers=headers)
    assert resp.status_code == 404


@pytest.mark.integration
def test_full_bread_lifecycle(authed):
    """Create → list → read → update → delete in one flow."""
    client, headers = authed

    created = client.post(
        "/calculations",
        headers=headers,
        json={"operation": "add", "a": 100, "b": 25},
    )
    assert created.status_code == 201
    calc_id = created.json()["id"]
    assert created.json()["result"] == 125

    assert any(
        c["id"] == calc_id for c in client.get("/calculations", headers=headers).json()
    )

    read = client.get(f"/calculations/{calc_id}", headers=headers)
    assert read.status_code == 200

    edited = client.put(
        f"/calculations/{calc_id}",
        headers=headers,
        json={"operation": "subtract", "a": 100, "b": 25},
    )
    assert edited.status_code == 200
    assert edited.json()["result"] == 75

    assert client.delete(f"/calculations/{calc_id}", headers=headers).status_code == 204
    assert client.get(f"/calculations/{calc_id}", headers=headers).status_code == 404
