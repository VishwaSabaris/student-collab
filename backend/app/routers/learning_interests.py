from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user, get_db
from app.models.learning_interest import LearningInterest
from app.models.user import User
from app.schemas.learning_interest import (
    LearningInterestCreate,
    LearningInterestResponse,
    LearningInterestUpdate,
)

router = APIRouter(
    prefix="/api/v1/learning-interests",
    tags=["Learning Interests"],
)


def get_owned_interest(
    db: Session,
    interest_id: UUID,
    user_id: UUID,
) -> LearningInterest:
    interest = db.scalar(
        select(LearningInterest).where(
            LearningInterest.id == interest_id,
            LearningInterest.user_id == user_id,
        )
    )
    if interest is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Learning interest not found.",
        )
    return interest


@router.post(
    "",
    response_model=LearningInterestResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_interest(
    payload: LearningInterestCreate,
    db: Session = Depends(get_db),  # noqa: B008
    current_user: User = Depends(get_current_user),  # noqa: B008
) -> LearningInterest:
    interest = LearningInterest(
        user_id=current_user.id,
        **payload.model_dump(),
    )
    db.add(interest)

    try:
        db.commit()
        db.refresh(interest)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This learning topic already exists for your account.",
        ) from None

    return interest


@router.get("", response_model=list[LearningInterestResponse])
def list_interests(
    db: Session = Depends(get_db),  # noqa: B008
    current_user: User = Depends(get_current_user),  # noqa: B008
) -> list[LearningInterest]:
    statement = (
        select(LearningInterest)
        .where(LearningInterest.user_id == current_user.id)
        .order_by(LearningInterest.topic)
    )
    return list(db.scalars(statement).all())


@router.patch(
    "/{interest_id}",
    response_model=LearningInterestResponse,
)
def update_interest(
    interest_id: UUID,
    payload: LearningInterestUpdate,
    db: Session = Depends(get_db),  # noqa: B008
    current_user: User = Depends(get_current_user),  # noqa: B008
) -> LearningInterest:
    updates = payload.model_dump(exclude_unset=True)

    if not updates:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Provide at least one field to update.",
        )

    if any(value is None for value in updates.values()):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Learning interest fields cannot be null.",
        )

    interest = get_owned_interest(db, interest_id, current_user.id)

    for field, value in updates.items():
        setattr(interest, field, value)

    try:
        db.commit()
        db.refresh(interest)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Could not update the learning interest because of a data conflict.",
        ) from None

    return interest


@router.delete(
    "/{interest_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_interest(
    interest_id: UUID,
    db: Session = Depends(get_db),  # noqa: B008
    current_user: User = Depends(get_current_user),  # noqa: B008
) -> None:
    interest = get_owned_interest(db, interest_id, current_user.id)
    db.delete(interest)
    db.commit()
