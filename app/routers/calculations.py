"""
Calculation BREAD endpoints (Browse / Read / Edit / Add / Delete).
All mutating + listing routes require a valid JWT from /users/login.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.crud import (
    CalculationNotFoundError,
    create_calculation,
    delete_calculation,
    get_calculation_by_id,
    list_calculations,
    update_calculation,
)
from app.database import get_db
from app.logger import logger
from app.models import User
from app.schemas import CalculationCreate, CalculationRead, CalculationUpdate
from app.security import get_current_user

router = APIRouter(prefix="/calculations", tags=["calculations"])


@router.get(
    "",
    response_model=list[CalculationRead],
    summary="Browse calculations",
)
def browse_calculations(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List calculations owned by the authenticated user."""
    return list_calculations(db, user=current_user)


@router.get(
    "/{calc_id}",
    response_model=CalculationRead,
    summary="Read one calculation",
)
def read_calculation(
    calc_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    calc = get_calculation_by_id(db, calc_id, user=current_user)
    if calc is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Calculation not found",
        )
    return calc


@router.post(
    "",
    response_model=CalculationRead,
    status_code=status.HTTP_201_CREATED,
    summary="Add a calculation",
)
def add_calculation(
    calc_in: CalculationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        calc = create_calculation(db, current_user, calc_in)
    except ValueError as exc:
        # e.g. division by zero
        logger.warning(f"Invalid calculation from {current_user.username}: {exc}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    logger.info(
        f"Calc created id={calc.id} by={current_user.username} "
        f"{calc.operation}({calc.a},{calc.b})={calc.result}"
    )
    return calc


@router.put(
    "/{calc_id}",
    response_model=CalculationRead,
    summary="Edit a calculation (full/partial via PUT)",
)
def edit_calculation(
    calc_id: int,
    calc_in: CalculationUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        calc = update_calculation(db, calc_id, calc_in, current_user)
    except CalculationNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    logger.info(f"Calc updated id={calc.id} by={current_user.username}")
    return calc


@router.patch(
    "/{calc_id}",
    response_model=CalculationRead,
    summary="Edit a calculation (PATCH alias)",
)
def patch_calculation(
    calc_id: int,
    calc_in: CalculationUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return edit_calculation(calc_id, calc_in, db, current_user)


@router.delete(
    "/{calc_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a calculation",
)
def remove_calculation(
    calc_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        delete_calculation(db, calc_id, current_user)
    except CalculationNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc

    logger.info(f"Calc deleted id={calc_id} by={current_user.username}")
    return None
