"""
User registration and login endpoints.

Assignment paths: POST /register and POST /login
Also kept under /users/* for OpenAPI grouping and backward compatibility.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.crud import (
    DuplicateUserError,
    InvalidCredentialsError,
    authenticate_user,
    create_user,
    list_users,
)
from app.database import get_db
from app.logger import logger
from app.schemas import Token, UserCreate, UserLogin, UserRead
from app.security import create_access_token, get_current_user

router = APIRouter(tags=["users"])


def _register_user(user_in: UserCreate, db: Session) -> Token:
    """Shared register logic – hash password, store user, return JWT."""
    try:
        user = create_user(db, user_in)
    except DuplicateUserError as exc:
        logger.warning(f"Duplicate registration: {exc}")
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc

    token = create_access_token(subject=user.username)
    logger.info(f"Registered user: {user.username}")
    return Token(
        access_token=token,
        token_type="bearer",
        user=user,
        message="Registration successful.",
    )


def _login_user(credentials: UserLogin, db: Session) -> Token:
    """Shared login logic – verify hash, return JWT or 401."""
    try:
        user = authenticate_user(db, credentials.email, credentials.password)
    except InvalidCredentialsError as exc:
        logger.warning(f"Failed login for email={credentials.email!r}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    token = create_access_token(subject=user.username)
    logger.info(f"User logged in: {user.username}")
    return Token(
        access_token=token,
        token_type="bearer",
        user=user,
        message="Login successful.",
    )


# ---------------------------------------------------------------------------
# Assignment routes: /register and /login
# ---------------------------------------------------------------------------


@router.post(
    "/register",
    response_model=Token,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user (returns JWT)",
)
def register(user_in: UserCreate, db: Session = Depends(get_db)):
    """Create a new account. Password is bcrypt-hashed before storage."""
    return _register_user(user_in, db)


@router.post(
    "/login",
    response_model=Token,
    summary="Login and receive a JWT",
)
def login(credentials: UserLogin, db: Session = Depends(get_db)):
    """Valid credentials → JWT. Invalid → 401 Unauthorized."""
    return _login_user(credentials, db)


# ---------------------------------------------------------------------------
# Aliases under /users for OpenAPI grouping
# ---------------------------------------------------------------------------


@router.post(
    "/users/register",
    response_model=Token,
    status_code=status.HTTP_201_CREATED,
    summary="Register (alias)",
    include_in_schema=False,
)
def register_alias(user_in: UserCreate, db: Session = Depends(get_db)):
    return _register_user(user_in, db)


@router.post(
    "/users/login",
    response_model=Token,
    summary="Login (alias)",
    include_in_schema=False,
)
def login_alias(credentials: UserLogin, db: Session = Depends(get_db)):
    return _login_user(credentials, db)


@router.get(
    "/users/me",
    response_model=UserRead,
    summary="Current authenticated user",
)
def read_me(current_user=Depends(get_current_user)):
    """Handy check that the Bearer token is valid."""
    return current_user


@router.get(
    "/users",
    response_model=list[UserRead],
    summary="List users (no password hashes)",
)
def get_users(db: Session = Depends(get_db)):
    return list_users(db)
