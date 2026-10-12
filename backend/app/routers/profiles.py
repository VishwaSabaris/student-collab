from collections.abc import Generator
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models.student_profile import StudentProfile
from app.models.user import User
from app.schemas.profile import ProfileCreate, ProfileResponse, ProfileUpdate

router = APIRouter(prefix="/api/v1/profiles", tags=["Profiles"])


def get_db() -> Generator[Session, None, None]:
    with SessionLocal() as session:
        yield session


@router.post(
    "",
    response_model=ProfileResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_profile(
    payload: ProfileCreate,
    db: Session = Depends(get_db),  # noqa: B008
) -> StudentProfile:
    user = db.get(User, payload.user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found.",
        )

    existing_profile = db.get(StudentProfile, payload.user_id)
    if existing_profile is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A profile already exists for this user.",
        )

    profile_data = payload.model_dump(
        exclude={"user_id"},
        mode="json",
    )
    profile = StudentProfile(
        user_id=payload.user_id,
        **profile_data,
    )
    db.add(profile)

    try:
        db.commit()
        db.refresh(profile)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Could not create the profile because of a data conflict.",
        ) from None

    return profile


@router.get("/{user_id}", response_model=ProfileResponse)
def get_profile(
    user_id: UUID,
    db: Session = Depends(get_db),  # noqa: B008
) -> StudentProfile:
    profile = db.get(StudentProfile, user_id)
    if profile is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Student profile not found.",
        )
    return profile


@router.put("/{user_id}", response_model=ProfileResponse)
def update_profile(
    user_id: UUID,
    payload: ProfileUpdate,
    db: Session = Depends(get_db),  # noqa: B008
) -> StudentProfile:
    profile = db.get(StudentProfile, user_id)
    if profile is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Student profile not found.",
        )

    updates = payload.model_dump(exclude_unset=True, mode="json")
    if "full_name" in updates and updates["full_name"] is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="full_name cannot be null.",
        )

    for field, value in updates.items():
        setattr(profile, field, value)

    try:
        db.commit()
        db.refresh(profile)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Could not update the profile because of a data conflict.",
        ) from None

    return profile
