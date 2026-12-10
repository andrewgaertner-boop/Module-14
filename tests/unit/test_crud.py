"""Unit tests for user + calculation CRUD helpers."""

import pytest

from app.crud import (
    CalculationNotFoundError,
    DuplicateUserError,
    InvalidCredentialsError,
    authenticate_user,
    create_calculation,
    create_user,
    delete_calculation,
    get_calculation_by_id,
    get_user_by_username,
    list_calculations,
    update_calculation,
)
from app.schemas import CalculationCreate, CalculationUpdate, UserCreate
from app.security import verify_password


@pytest.mark.unit
def test_create_user_hashes_password(db_session):
    user = create_user(
        db_session,
        UserCreate(username="dave", email="dave@example.com", password="SuperSecret1"),
    )
    assert user.password_hash != "SuperSecret1"
    assert verify_password("SuperSecret1", user.password_hash)


@pytest.mark.unit
def test_duplicate_username_raises(db_session):
    create_user(
        db_session,
        UserCreate(username="eve", email="eve1@example.com", password="password123"),
    )
    with pytest.raises(DuplicateUserError, match="Username"):
        create_user(
            db_session,
            UserCreate(username="eve", email="eve2@example.com", password="password123"),
        )


@pytest.mark.unit
def test_authenticate_success_and_failure(db_session):
    create_user(
        db_session,
        UserCreate(username="gina", email="gina@example.com", password="password123"),
    )
    user = authenticate_user(db_session, "gina@example.com", "password123")
    assert user.username == "gina"

    with pytest.raises(InvalidCredentialsError):
        authenticate_user(db_session, "gina@example.com", "nope")


@pytest.mark.unit
def test_calculation_crud_lifecycle(db_session):
    user = create_user(
        db_session,
        UserCreate(username="calc", email="calc@example.com", password="password123"),
    )
    calc = create_calculation(
        db_session, user, CalculationCreate(operation="add", a=4, b=6)
    )
    assert calc.result == 10
    assert get_calculation_by_id(db_session, calc.id, user=user) is not None
    assert len(list_calculations(db_session, user=user)) == 1

    updated = update_calculation(
        db_session,
        calc.id,
        CalculationUpdate(operation="multiply", a=4, b=6),
        user,
    )
    assert updated.result == 24

    delete_calculation(db_session, calc.id, user)
    assert get_calculation_by_id(db_session, calc.id, user=user) is None


@pytest.mark.unit
def test_delete_missing_calc_raises(db_session):
    user = create_user(
        db_session,
        UserCreate(username="solo", email="solo@example.com", password="password123"),
    )
    with pytest.raises(CalculationNotFoundError):
        delete_calculation(db_session, 999, user)


@pytest.mark.unit
def test_get_user_helpers(db_session):
    create_user(
        db_session,
        UserCreate(username="lookup", email="lookup@example.com", password="password123"),
    )
    assert get_user_by_username(db_session, "lookup") is not None
    assert get_user_by_username(db_session, "missing") is None
