from datetime import UTC, datetime
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_admin, get_db
from app.models.community import CommunityPost, CommunityReport
from app.models.hackathon import Hackathon
from app.models.student_profile import StudentProfile
from app.models.team import Team
from app.models.user import User
from app.routers.community import _hydrate_posts
from app.schemas.admin import (
    AdminPostModerationRequest,
    AdminStatsResponse,
    AdminUserListResponse,
    AdminUserResponse,
    AdminUserUpdate,
)
from app.schemas.community import CommunityPostListResponse, CommunityPostResponse
from app.schemas.hackathon import HackathonListResponse

router = APIRouter(prefix="/api/v1/admin", tags=["Administration"])


@router.get("/stats", response_model=AdminStatsResponse)
def get_admin_stats(
    db: Session = Depends(get_db),  # noqa: B008
    _admin: User = Depends(get_current_admin),  # noqa: B008
) -> AdminStatsResponse:
    return AdminStatsResponse(
        total_users=db.scalar(select(func.count()).select_from(User)) or 0,
        active_users=db.scalar(
            select(func.count()).select_from(User).where(User.is_active.is_(True))
        )
        or 0,
        total_hackathons=db.scalar(select(func.count()).select_from(Hackathon)) or 0,
        published_hackathons=db.scalar(
            select(func.count())
            .select_from(Hackathon)
            .where(Hackathon.status == "published")
        )
        or 0,
        total_teams=db.scalar(select(func.count()).select_from(Team)) or 0,
        total_posts=db.scalar(select(func.count()).select_from(CommunityPost)) or 0,
    )


@router.get("/users", response_model=AdminUserListResponse)
def list_users(
    search: str | None = Query(default=None, max_length=100),
    limit: int = Query(default=25, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),  # noqa: B008
    _admin: User = Depends(get_current_admin),  # noqa: B008
) -> AdminUserListResponse:
    statement = select(User)
    if search and search.strip():
        term = f"%{search.strip().lower()}%"
        statement = statement.where(func.lower(User.email).like(term))

    total = (
        db.scalar(select(func.count()).select_from(statement.order_by(None).subquery()))
        or 0
    )
    users = list(
        db.scalars(
            statement.order_by(User.created_at.desc()).limit(limit).offset(offset)
        ).all()
    )
    user_ids = [u.id for u in users]
    profiles = (
        {
            p.user_id: p.full_name
            for p in db.scalars(
                select(StudentProfile).where(StudentProfile.user_id.in_(user_ids))
            ).all()
        }
        if user_ids
        else {}
    )
    items = [
        AdminUserResponse(
            id=u.id,
            email=u.email,
            full_name=profiles.get(u.id),
            is_active=u.is_active,
            is_admin=u.is_admin,
            created_at=u.created_at,
            updated_at=u.updated_at,
        )
        for u in users
    ]
    return AdminUserListResponse(
        items=items,
        total=total,
        limit=limit,
        offset=offset,
    )


@router.patch("/users/{user_id}", response_model=AdminUserResponse)
def update_user_admin(
    user_id: UUID,
    payload: AdminUserUpdate,
    db: Session = Depends(get_db),  # noqa: B008
    admin: User = Depends(get_current_admin),  # noqa: B008
) -> AdminUserResponse:
    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Provide is_active or is_admin to update.",
        )

    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found.",
        )

    if user.id == admin.id:
        if updates.get("is_active") is False:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Administrators cannot deactivate their own account.",
            )
        if updates.get("is_admin") is False:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Administrators cannot revoke their own admin privileges.",
            )

    for field, value in updates.items():
        if value is not None:
            setattr(user, field, value)

    db.commit()
    db.refresh(user)
    profile = db.get(StudentProfile, user.id)
    return AdminUserResponse(
        id=user.id,
        email=user.email,
        full_name=profile.full_name if profile else None,
        is_active=user.is_active,
        is_admin=user.is_admin,
        created_at=user.created_at,
        updated_at=user.updated_at,
    )


@router.get("/hackathons", response_model=HackathonListResponse)
def list_all_hackathons_admin(
    status_filter: str | None = Query(default=None, alias="status"),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),  # noqa: B008
    _admin: User = Depends(get_current_admin),  # noqa: B008
) -> HackathonListResponse:
    statement = select(Hackathon)
    if status_filter:
        statement = statement.where(Hackathon.status == status_filter.strip().lower())

    total = (
        db.scalar(select(func.count()).select_from(statement.order_by(None).subquery()))
        or 0
    )
    items = list(
        db.scalars(
            statement.order_by(Hackathon.created_at.desc()).limit(limit).offset(offset)
        ).all()
    )
    return HackathonListResponse(
        items=items,
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/community/posts", response_model=CommunityPostListResponse)
def list_all_posts_admin(
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),  # noqa: B008
    _admin: User = Depends(get_current_admin),  # noqa: B008
) -> CommunityPostListResponse:
    total = db.scalar(select(func.count()).select_from(CommunityPost)) or 0
    rows = list(
        db.scalars(
            select(CommunityPost)
            .order_by(CommunityPost.created_at.desc())
            .limit(limit)
            .offset(offset)
        ).all()
    )
    return CommunityPostListResponse(
        items=_hydrate_posts(db, rows),
        total=total,
        limit=limit,
        offset=offset,
    )


@router.patch(
    "/community/posts/{post_id}/moderate",
    response_model=CommunityPostResponse,
)
def moderate_post(
    post_id: UUID,
    payload: AdminPostModerationRequest,
    db: Session = Depends(get_db),  # noqa: B008
    _admin: User = Depends(get_current_admin),  # noqa: B008
) -> CommunityPostResponse:
    post = db.get(CommunityPost, post_id)
    if post is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post not found.",
        )
    post.is_hidden = payload.is_hidden
    db.commit()
    db.refresh(post)
    return _hydrate_posts(db, [post])[0]


class AdminIdentityReviewRequest(BaseModel):
    status: Literal["approved", "rejected"]
    notes: str | None = Field(default=None, max_length=1000)


@router.get("/verifications")
def list_identity_verifications(
    status_filter: str | None = Query(default=None, alias="status"),
    db: Session = Depends(get_db),  # noqa: B008
    _admin: User = Depends(get_current_admin),  # noqa: B008
) -> list[dict]:
    statement = select(StudentProfile)
    if status_filter:
        statement = statement.where(
            StudentProfile.identity_review_status == status_filter.strip().lower()
        )
    else:
        statement = statement.where(
            StudentProfile.identity_review_status != "unsubmitted"
        )
    profiles = list(
        db.scalars(statement.order_by(StudentProfile.updated_at.desc())).all()
    )
    return [
        {
            "user_id": str(p.user_id),
            "full_name": p.full_name,
            "college": p.college,
            "college_email_verified": p.college_email_verified,
            "github_verified": p.github_verified,
            "github_username": p.github_username,
            "identity_review_status": p.identity_review_status,
            "identity_reviewed_at": p.identity_reviewed_at,
            "identity_review_notes": p.identity_review_notes,
        }
        for p in profiles
    ]


@router.patch("/verifications/{user_id}")
def review_identity_verification(
    user_id: UUID,
    payload: AdminIdentityReviewRequest,
    db: Session = Depends(get_db),  # noqa: B008
    admin: User = Depends(get_current_admin),  # noqa: B008
) -> dict:
    profile = db.get(StudentProfile, user_id)
    if profile is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Student profile not found.",
        )
    profile.identity_review_status = payload.status
    profile.identity_reviewed_by = admin.id
    profile.identity_reviewed_at = datetime.now(UTC)
    profile.identity_review_notes = payload.notes.strip() if payload.notes else None
    db.commit()
    db.refresh(profile)
    return {
        "user_id": str(profile.user_id),
        "identity_review_status": profile.identity_review_status,
        "identity_reviewed_by": str(profile.identity_reviewed_by),
        "identity_reviewed_at": profile.identity_reviewed_at,
        "identity_review_notes": profile.identity_review_notes,
    }


@router.get("/community/reports")
def list_community_reports(
    db: Session = Depends(get_db),  # noqa: B008
    _admin: User = Depends(get_current_admin),  # noqa: B008
) -> list[dict]:
    reports = list(
        db.scalars(
            select(CommunityReport).order_by(CommunityReport.created_at.desc())
        ).all()
    )
    return [
        {
            "id": str(r.id),
            "post_id": str(r.post_id),
            "reporter_id": str(r.reporter_id),
            "reason": r.reason,
            "status": r.status,
            "created_at": r.created_at,
        }
        for r in reports
    ]
