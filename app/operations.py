"""
operations.py
-------------
Core arithmetic operations for the FastAPI calculator.
"""

from typing import Union

Number = Union[int, float]


def add(a: Number, b: Number) -> float:
    """Return the sum of two numbers."""
    return float(a) + float(b)


def subtract(a: Number, b: Number) -> float:
    """Return the difference between two numbers."""
    return float(a) - float(b)


def multiply(a: Number, b: Number) -> float:
    """Return the product of two numbers."""
    return float(a) * float(b)


def divide(a: Number, b: Number) -> float:
    """Return the quotient of two numbers. Raises ValueError on division by zero."""
    if float(b) == 0:
        raise ValueError("Cannot divide by zero")
    return float(a) / float(b)
