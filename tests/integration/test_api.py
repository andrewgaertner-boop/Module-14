"""Smoke tests for health + quick calculator endpoints."""

import pytest
from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


@pytest.mark.integration
@pytest.mark.parametrize(
    "endpoint,a,b,expected",
    [
        ("/add", 2, 3, 5.0),
        ("/subtract", 5, 3, 2.0),
        ("/multiply", 2, 3, 6.0),
        ("/divide", 6, 3, 2.0),
    ],
)
def test_happy_path_operations(endpoint, a, b, expected):
    resp = client.post(endpoint, json={"a": a, "b": b})
    assert resp.status_code == 200
    assert resp.json()["result"] == pytest.approx(expected)


@pytest.mark.integration
def test_divide_by_zero_returns_400():
    resp = client.post("/divide", json={"a": 1, "b": 0})
    assert resp.status_code == 400
    assert "error" in resp.json()


@pytest.mark.integration
def test_health_endpoint():
    resp = client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert data["module"] == 14
