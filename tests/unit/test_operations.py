"""Unit tests for calculator arithmetic operations."""

import pytest

from app.operations import add, divide, multiply, subtract


@pytest.mark.unit
@pytest.mark.parametrize(
    "a,b,expected",
    [(1, 2, 3.0), (0, 0, 0.0), (-1, 5, 4.0), (1.5, 2.5, 4.0)],
)
def test_add(a, b, expected):
    assert add(a, b) == pytest.approx(expected)


@pytest.mark.unit
def test_subtract():
    assert subtract(10, 3) == 7.0


@pytest.mark.unit
def test_multiply():
    assert multiply(4, 2.5) == 10.0


@pytest.mark.unit
def test_divide():
    assert divide(9, 3) == 3.0


@pytest.mark.unit
def test_divide_by_zero():
    with pytest.raises(ValueError, match="zero"):
        divide(1, 0)
