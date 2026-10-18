from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user, get_db
from app.models.student_skill import StudentSkill
from app.models.user import User
from app.schemas.skill import SkillCreate, SkillResponse, SkillUpdate

router = APIRouter(prefix="/api/v1/skills", tags=["Skills"])


def get_owned_skill(
    db: Session,
    skill_id: UUID,
    user_id: UUID,
) -> StudentSkill:
    skill = db.scalar(
        select(StudentSkill).where(
            StudentSkill.id == skill_id,
            StudentSkill.user_id == user_id,
        )
    )
    if skill is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Skill not found.",
        )
    return skill


@router.post(
    "",
    response_model=SkillResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_skill(
    payload: SkillCreate,
    db: Session = Depends(get_db),  # noqa: B008
    current_user: User = Depends(get_current_user),  # noqa: B008
) -> StudentSkill:
    skill = StudentSkill(
        user_id=current_user.id,
        **payload.model_dump(),
    )
    db.add(skill)

    try:
        db.commit()
        db.refresh(skill)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A skill with this name already exists.",
        ) from None

    return skill


@router.get("", response_model=list[SkillResponse])
def list_skills(
    db: Session = Depends(get_db),  # noqa: B008
    current_user: User = Depends(get_current_user),  # noqa: B008
) -> list[StudentSkill]:
    statement = (
        select(StudentSkill)
        .where(StudentSkill.user_id == current_user.id)
        .order_by(StudentSkill.name)
    )
    return list(db.scalars(statement).all())


@router.patch("/{skill_id}", response_model=SkillResponse)
def update_skill(
    skill_id: UUID,
    payload: SkillUpdate,
    db: Session = Depends(get_db),  # noqa: B008
    current_user: User = Depends(get_current_user),  # noqa: B008
) -> StudentSkill:
    updates = payload.model_dump(exclude_unset=True)

    if not updates:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Provide at least one field to update.",
        )

    if any(value is None for value in updates.values()):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Skill fields cannot be null.",
        )

    skill = get_owned_skill(db, skill_id, current_user.id)

    for field, value in updates.items():
        setattr(skill, field, value)

    try:
        db.commit()
        db.refresh(skill)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Could not update the skill because of a data conflict.",
        ) from None

    return skill


@router.delete(
    "/{skill_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_skill(
    skill_id: UUID,
    db: Session = Depends(get_db),  # noqa: B008
    current_user: User = Depends(get_current_user),  # noqa: B008
) -> None:
    skill = get_owned_skill(db, skill_id, current_user.id)
    db.delete(skill)
    db.commit()
