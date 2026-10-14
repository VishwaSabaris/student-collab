from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user, get_db
from app.models.learning_interest import LearningInterest
from app.models.student_profile import StudentProfile
from app.models.student_project import StudentProject
from app.models.student_skill import StudentSkill
from app.models.user import User
from app.schemas.student_discovery import (
    DiscoveredLearningInterest,
    DiscoveredProject,
    DiscoveredSkill,
    StudentDiscoveryResponse,
    StudentSummary,
)

router = APIRouter(prefix="/api/v1/students", tags=["Student Discovery"])


@router.get("", response_model=StudentDiscoveryResponse)
def discover_students(
    q: str | None = Query(default=None, max_length=100),
    skill: str | None = Query(default=None, max_length=80),
    topic: str | None = Query(default=None, max_length=100),
    limit: int = Query(default=12, ge=1, le=50),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),  # noqa: B008
    current_user: User = Depends(get_current_user),  # noqa: B008
) -> StudentDiscoveryResponse:
    statement = (
        select(StudentProfile)
        .join(User, User.id == StudentProfile.user_id)
        .where(
            User.is_active.is_(True),
            StudentProfile.user_id != current_user.id,
        )
    )

    if q and q.strip():
        search = f"%{q.strip()}%"
        statement = statement.where(
            or_(
                StudentProfile.full_name.ilike(search),
                StudentProfile.college.ilike(search),
                StudentProfile.department.ilike(search),
            )
        )

    if skill and skill.strip():
        matching_skill_users = select(StudentSkill.user_id).where(
            func.lower(StudentSkill.name).contains(skill.strip().lower())
        )
        statement = statement.where(
            StudentProfile.user_id.in_(matching_skill_users)
        )

    if topic and topic.strip():
        matching_topic_users = select(LearningInterest.user_id).where(
            func.lower(LearningInterest.topic).contains(topic.strip().lower())
        )
        statement = statement.where(
            StudentProfile.user_id.in_(matching_topic_users)
        )

    count_statement = select(func.count()).select_from(
        statement.order_by(None).subquery()
    )
    total = db.scalar(count_statement) or 0

    profiles = db.scalars(
        statement.order_by(
            StudentProfile.full_name.asc(),
            StudentProfile.user_id.asc(),
        ).limit(limit).offset(offset)
    ).all()

    profile_ids = [profile.user_id for profile in profiles]

    if not profile_ids:
        return StudentDiscoveryResponse(
            items=[],
            total=total,
            limit=limit,
            offset=offset,
        )

    skills = db.scalars(
        select(StudentSkill)
        .where(StudentSkill.user_id.in_(profile_ids))
        .order_by(StudentSkill.name.asc())
    ).all()

    projects = db.scalars(
        select(StudentProject)
        .where(StudentProject.user_id.in_(profile_ids))
        .order_by(StudentProject.created_at.desc())
    ).all()

    interests = db.scalars(
        select(LearningInterest)
        .where(LearningInterest.user_id.in_(profile_ids))
        .order_by(LearningInterest.topic.asc())
    ).all()

    skills_by_user: dict = {}
    for item in skills:
        skills_by_user.setdefault(item.user_id, []).append(
            DiscoveredSkill.model_validate(item)
        )

    projects_by_user: dict = {}
    for item in projects:
        projects_by_user.setdefault(item.user_id, []).append(
            DiscoveredProject.model_validate(item)
        )

    interests_by_user: dict = {}
    for item in interests:
        interests_by_user.setdefault(item.user_id, []).append(
            DiscoveredLearningInterest.model_validate(item)
        )

    items = [
        StudentSummary(
            user_id=profile.user_id,
            full_name=profile.full_name,
            college=profile.college,
            department=profile.department,
            year_of_study=profile.year_of_study,
            bio=profile.bio,
            github_url=profile.github_url,
            linkedin_url=profile.linkedin_url,
            skills=skills_by_user.get(profile.user_id, []),
            projects=projects_by_user.get(profile.user_id, []),
            learning_interests=interests_by_user.get(profile.user_id, []),
        )
        for profile in profiles
    ]

    return StudentDiscoveryResponse(
        items=items,
        total=total,
        limit=limit,
        offset=offset,
    )
