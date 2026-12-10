"""Unit tests for Pydantic user + calculation schemas."""

from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from app.schemas import CalculationCreate, CalculationRead, UserCreate, UserLogin, UserRead


@pytest.mark.unit
def test_user_create_valid():
    user = UserCreate(
        username="alice",
        email="alice@example.com",
        password="password123",
    )
    assert user.username == "alice"


@pytest.mark.unit
def test_user_create_derives_username_from_email():
    user = UserCreate(email="bob.smith@example.com", password="password123")
    assert user.username == "bob_smith"


@pytest.mark.unit
def test_user_create_rejects_invalid_email():
    with pytest.raises(ValidationError):
        UserCreate(
            username="bob",
            email="not-an-email",
            password="password123",
        )


@pytest.mark.unit
def test_user_create_rejects_short_password():
    with pytest.raises(ValidationError):
        UserCreate(
            username="bob",
            email="bob@example.com",
            password="short",
        )


@pytest.mark.unit
def test_user_login_schema_uses_email():
    login = UserLogin(email="alice@example.com", password="password123")
    assert login.email == "alice@example.com"


@pytest.mark.unit
def test_user_read_omits_password_fields():
    fields = set(UserRead.model_fields.keys())
    assert "password" not in fields
    assert "password_hash" not in fields


@pytest.mark.unit
def test_calculation_create_valid_ops():
    for op in ("add", "subtract", "multiply", "divide"):
        calc = CalculationCreate(operation=op, a=1, b=2)
        assert calc.operation == op


@pytest.mark.unit
def test_calculation_create_rejects_bad_op():
    with pytest.raises(ValidationError):
        CalculationCreate(operation="power", a=2, b=3)


@pytest.mark.unit
def test_calculation_read_from_attributes():
    class FakeCalc:
        id = 1
        user_id = 7
        operation = "add"
        a = 2.0
        b = 3.0
        result = 5.0
        created_at = datetime(2024, 1, 1, tzinfo=timezone.utc)
        updated_at = datetime(2024, 1, 1, tzinfo=timezone.utc)

    read = CalculationRead.model_validate(FakeCalc())
    assert read.result == 5.0
    assert read.user_id == 7
