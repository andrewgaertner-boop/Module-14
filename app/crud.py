"""
crud.py
-------
Database helpers for User and Calculation create / lookup / update / delete.
"""

from datetime import datetime, timezone

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Calculation, User
from app.operations import add, divide, multiply, subtract
from app.schemas import CalculationCreate, CalculationUpdate, UserCreate
from app.security import hash_password, verify_password


class DuplicateUserError(Exception):
    """Raised when username or email already exists."""


class CalculationNotFoundError(Exception):
    """Raised when a calculation id does not exist (or is not owned by the user)."""


class InvalidCredentialsError(Exception):
    """Raised when login email/password do not match."""


# ---------------------------------------------------------------------------
# Users
# ---------------------------------------------------------------------------


def get_user_by_username(db: Session, username: str) -> User | None:
    return db.query(User).filter(User.username == username).first()


def get_user_by_email(db: Session, email: str) -> User | None:
    return db.query(User).filter(User.email == email).first()


def get_user_by_id(db: Session, user_id: int) -> User | None:
    return db.query(User).filter(User.id == user_id).first()


def create_user(db: Session, user_in: UserCreate) -> User:
    """Persist a new user with a hashed password. Enforces uniqueness."""
    if get_user_by_username(db, user_in.username):
        raise DuplicateUserError("Username already registered")
    if get_user_by_email(db, user_in.email):
        raise DuplicateUserError("Email already registered")

    user = User(
        username=user_in.username,
        email=user_in.email,
        password_hash=hash_password(user_in.password),
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise DuplicateUserError("Username or email already registered") from exc

    db.refresh(user)
    return user


def authenticate_user(db: Session, email: str, password: str) -> User:
    """Verify email + password and return the user, or raise InvalidCredentialsError."""
    user = get_user_by_email(db, email)
    if user is None or not verify_password(password, user.password_hash):
        raise InvalidCredentialsError("Invalid email or password")
    return user


def list_users(db: Session) -> list[User]:
    return db.query(User).order_by(User.id).all()


# ---------------------------------------------------------------------------
# Calculations
# ---------------------------------------------------------------------------

_OPS = {
    "add": add,
    "subtract": subtract,
    "multiply": multiply,
    "divide": divide,
}


def compute_result(operation: str, a: float, b: float) -> float:
    """Run the math for a named operation. Raises ValueError for bad ops / div0."""
    fn = _OPS.get(operation)
    if fn is None:
        raise ValueError(f"Unsupported operation: {operation}")
    return fn(a, b)


def create_calculation(
    db: Session, user: User, calc_in: CalculationCreate
) -> Calculation:
    result = compute_result(calc_in.operation, calc_in.a, calc_in.b)
    calc = Calculation(
        user_id=user.id,
        operation=calc_in.operation,
        a=calc_in.a,
        b=calc_in.b,
        result=result,
    )
    db.add(calc)
    db.commit()
    db.refresh(calc)
    return calc


def list_calculations(db: Session, user: User | None = None) -> list[Calculation]:
    query = db.query(Calculation)
    if user is not None:
        query = query.filter(Calculation.user_id == user.id)
    return query.order_by(Calculation.id).all()


def get_calculation_by_id(
    db: Session, calc_id: int, user: User | None = None
) -> Calculation | None:
    query = db.query(Calculation).filter(Calculation.id == calc_id)
    if user is not None:
        query = query.filter(Calculation.user_id == user.id)
    return query.first()


def update_calculation(
    db: Session,
    calc_id: int,
    calc_in: CalculationUpdate,
    user: User,
) -> Calculation:
    calc = get_calculation_by_id(db, calc_id, user=user)
    if calc is None:
        raise CalculationNotFoundError("Calculation not found")

    if calc_in.operation is not None:
        calc.operation = calc_in.operation
    if calc_in.a is not None:
        calc.a = calc_in.a
    if calc_in.b is not None:
        calc.b = calc_in.b

    calc.result = compute_result(calc.operation, calc.a, calc.b)
    calc.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(calc)
    return calc


def delete_calculation(db: Session, calc_id: int, user: User) -> None:
    calc = get_calculation_by_id(db, calc_id, user=user)
    if calc is None:
        raise CalculationNotFoundError("Calculation not found")
    db.delete(calc)
    db.commit()
