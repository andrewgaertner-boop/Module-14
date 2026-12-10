"""Unit tests for password hashing and JWT helpers."""

import pytest

from app.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


@pytest.mark.unit
def test_hash_and_verify_roundtrip():
    hashed = hash_password("MySecretPass1")
    assert hashed != "MySecretPass1"
    assert verify_password("MySecretPass1", hashed)
    assert not verify_password("WrongPass", hashed)


@pytest.mark.unit
def test_same_password_different_salts():
    h1 = hash_password("SamePass99")
    h2 = hash_password("SamePass99")
    assert h1 != h2
    assert verify_password("SamePass99", h1)
    assert verify_password("SamePass99", h2)


@pytest.mark.unit
def test_jwt_create_and_decode():
    token = create_access_token("alice")
    assert decode_access_token(token) == "alice"
