from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user, get_db
from app.models.community import (
    CommunityComment,
    CommunityPost,
    CommunityReaction,
    CommunityReport,
)
from app.models.student_profile import StudentProfile
from app.models.user import User
from app.schemas.community import (
    CommunityCommentCreate,
    CommunityCommentResponse,
    CommunityPostCreate,
    CommunityPostListResponse,
    CommunityPostResponse,
    CommunityPostUpdate,
    CommunityReactionRequest,
    CommunityReportRequest,
)
from app.services import notification_service

router = APIRouter(prefix="/api/v1/community", tags=["Community"])


def _author_names(db: Session, user_ids: list[UUID]) -> dict[UUID, str]:
    if not user_ids:
        return {}
    profiles = {
        p.user_id: p.full_name
        for p in db.scalars(
            select(StudentProfile).where(StudentProfile.user_id.in_(user_ids))
        ).all()
    }
    users = {
        u.id: u.email.split("@")[0]
        for u in db.scalars(select(User).where(User.id.in_(user_ids))).all()
    }
    return {uid: profiles.get(uid) or users.get(uid) or "Student" for uid in user_ids}


def _hydrate_posts(
    db: Session,
    posts: list[CommunityPost],
    viewer_id: UUID | None = None,
) -> list[CommunityPostResponse]:
    if not posts:
        return []
    post_ids = [p.id for p in posts]
    names = _author_names(db, list({p.author_id for p in posts}))
    counts = dict(
        db.execute(
            select(CommunityComment.post_id, func.count(CommunityComment.id))
            .where(
                CommunityComment.post_id.in_(post_ids),
                CommunityComment.is_hidden.is_(False),
            )
            .group_by(CommunityComment.post_id)
        ).all()
    )
    reaction_counts = dict(
        db.execute(
            select(CommunityReaction.post_id, func.count(CommunityReaction.id))
            .where(CommunityReaction.post_id.in_(post_ids))
            .group_by(CommunityReaction.post_id)
        ).all()
    )
    user_reactions: dict[UUID, str] = {}
    if viewer_id is not None:
        for r in db.scalars(
            select(CommunityReaction).where(
                CommunityReaction.post_id.in_(post_ids),
                CommunityReaction.user_id == viewer_id,
            )
        ).all():
            user_reactions[r.post_id] = r.reaction_type

    return [
        CommunityPostResponse(
            id=p.id,
            author_id=p.author_id,
            author_name=names.get(p.author_id, "Student"),
            title=p.title,
            content=p.content,
            category=p.category,
            is_hidden=p.is_hidden,
            comment_count=counts.get(p.id, 0),
            reaction_count=reaction_counts.get(p.id, 0),
            user_reaction=user_reactions.get(p.id),
            created_at=p.created_at,
            updated_at=p.updated_at,
        )
        for p in posts
    ]


@router.get("/posts", response_model=CommunityPostListResponse)
def list_posts(
    category: str | None = Query(default=None),
    search: str | None = Query(default=None, max_length=100),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),  # noqa: B008
    _current_user: User = Depends(get_current_user),  # noqa: B008
) -> CommunityPostListResponse:
    statement = select(CommunityPost).where(CommunityPost.is_hidden.is_(False))
    if category:
        statement = statement.where(CommunityPost.category == category.strip().lower())
    if search and search.strip():
        term = f"%{search.strip()}%"
        statement = statement.where(
            or_(
                CommunityPost.title.ilike(term),
                CommunityPost.content.ilike(term),
            )
        )

    total = (
        db.scalar(select(func.count()).select_from(statement.order_by(None).subquery()))
        or 0
    )
    rows = list(
        db.scalars(
            statement.order_by(CommunityPost.created_at.desc())
            .limit(limit)
            .offset(offset)
        ).all()
    )
    return CommunityPostListResponse(
        items=_hydrate_posts(db, rows, _current_user.id),
        total=total,
        limit=limit,
        offset=offset,
    )


@router.post(
    "/posts",
    response_model=CommunityPostResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_post(
    payload: CommunityPostCreate,
    db: Session = Depends(get_db),  # noqa: B008
    current_user: User = Depends(get_current_user),  # noqa: B008
) -> CommunityPostResponse:
    post = CommunityPost(
        author_id=current_user.id,
        title=payload.title.strip(),
        content=payload.content.strip(),
        category=payload.category,
    )
    db.add(post)
    db.commit()
    db.refresh(post)
    return _hydrate_posts(db, [post])[0]


@router.patch("/posts/{post_id}", response_model=CommunityPostResponse)
def update_post(
    post_id: UUID,
    payload: CommunityPostUpdate,
    db: Session = Depends(get_db),  # noqa: B008
    current_user: User = Depends(get_current_user),  # noqa: B008
) -> CommunityPostResponse:
    post = db.get(CommunityPost, post_id)
    if post is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post not found.",
        )
    if post.author_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only edit your own posts.",
        )

    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Provide at least one field to update.",
        )
    for field, value in updates.items():
        if value is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail=f"{field} cannot be null.",
            )
        setattr(post, field, value.strip() if isinstance(value, str) else value)

    db.commit()
    db.refresh(post)
    return _hydrate_posts(db, [post])[0]


@router.delete("/posts/{post_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_post(
    post_id: UUID,
    db: Session = Depends(get_db),  # noqa: B008
    current_user: User = Depends(get_current_user),  # noqa: B008
) -> Response:
    post = db.get(CommunityPost, post_id)
    if post is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post not found.",
        )
    if post.author_id != current_user.id and not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to delete this post.",
        )
    db.delete(post)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get(
    "/posts/{post_id}/comments",
    response_model=list[CommunityCommentResponse],
)
def list_comments(
    post_id: UUID,
    db: Session = Depends(get_db),  # noqa: B008
    _current_user: User = Depends(get_current_user),  # noqa: B008
) -> list[CommunityCommentResponse]:
    post = db.get(CommunityPost, post_id)
    if post is None or post.is_hidden:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post not found.",
        )
    rows = list(
        db.scalars(
            select(CommunityComment)
            .where(
                CommunityComment.post_id == post_id,
                CommunityComment.is_hidden.is_(False),
            )
            .order_by(CommunityComment.created_at.asc())
        ).all()
    )
    names = _author_names(db, list({c.author_id for c in rows}))
    return [
        CommunityCommentResponse(
            id=c.id,
            post_id=c.post_id,
            author_id=c.author_id,
            author_name=names.get(c.author_id, "Student"),
            content=c.content,
            is_hidden=c.is_hidden,
            created_at=c.created_at,
            updated_at=c.updated_at,
        )
        for c in rows
    ]


@router.post(
    "/posts/{post_id}/comments",
    response_model=CommunityCommentResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_comment(
    post_id: UUID,
    payload: CommunityCommentCreate,
    db: Session = Depends(get_db),  # noqa: B008
    current_user: User = Depends(get_current_user),  # noqa: B008
) -> CommunityCommentResponse:
    post = db.get(CommunityPost, post_id)
    if post is None or post.is_hidden:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post not found.",
        )
    content = payload.content.strip()
    if not content:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Comment content cannot be blank.",
        )
    comment = CommunityComment(
        post_id=post_id,
        author_id=current_user.id,
        content=content,
    )
    db.add(comment)
    db.flush()
    names = _author_names(db, [current_user.id])
    author_name = names.get(current_user.id, "Student")
    if post.author_id != current_user.id:
        notification_service.create_notification(
            db=db,
            recipient_id=post.author_id,
            notification_type="community_comment",
            title=f"{author_name} commented on your post",
            message=content[:180],
            resource_type="community_post",
            resource_id=post.id,
        )
    db.commit()
    db.refresh(comment)
    return CommunityCommentResponse(
        id=comment.id,
        post_id=comment.post_id,
        author_id=comment.author_id,
        author_name=author_name,
        content=comment.content,
        is_hidden=comment.is_hidden,
        created_at=comment.created_at,
        updated_at=comment.updated_at,
    )


@router.delete("/comments/{comment_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_comment(
    comment_id: UUID,
    db: Session = Depends(get_db),  # noqa: B008
    current_user: User = Depends(get_current_user),  # noqa: B008
) -> Response:
    comment = db.get(CommunityComment, comment_id)
    if comment is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Comment not found.",
        )
    if comment.author_id != current_user.id and not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to delete this comment.",
        )
    db.delete(comment)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/posts/{post_id}/react")
def react_to_post(
    post_id: UUID,
    payload: CommunityReactionRequest,
    db: Session = Depends(get_db),  # noqa: B008
    current_user: User = Depends(get_current_user),  # noqa: B008
) -> dict[str, str]:
    post = db.get(CommunityPost, post_id)
    if post is None or post.is_hidden:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post not found.",
        )

    existing = db.scalar(
        select(CommunityReaction).where(
            CommunityReaction.post_id == post_id,
            CommunityReaction.user_id == current_user.id,
        )
    )
    if existing is not None:
        existing.reaction_type = payload.reaction_type
    else:
        db.add(
            CommunityReaction(
                post_id=post_id,
                user_id=current_user.id,
                reaction_type=payload.reaction_type,
            )
        )
        if post.author_id != current_user.id:
            names = _author_names(db, [current_user.id])
            actor = names.get(current_user.id, "A student")
            notification_service.create_notification(
                db=db,
                recipient_id=post.author_id,
                notification_type="community_reaction",
                title=f"{actor} reacted to your post",
                message=f"Reacted ({payload.reaction_type}) to: {post.title}",
                resource_type="community_post",
                resource_id=post.id,
            )
    db.commit()
    return {"reaction_type": payload.reaction_type}


@router.delete("/posts/{post_id}/react", status_code=status.HTTP_204_NO_CONTENT)
def remove_reaction(
    post_id: UUID,
    db: Session = Depends(get_db),  # noqa: B008
    current_user: User = Depends(get_current_user),  # noqa: B008
) -> Response:
    existing = db.scalar(
        select(CommunityReaction).where(
            CommunityReaction.post_id == post_id,
            CommunityReaction.user_id == current_user.id,
        )
    )
    if existing is not None:
        db.delete(existing)
        db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/posts/{post_id}/report", status_code=status.HTTP_201_CREATED)
def report_post(
    post_id: UUID,
    payload: CommunityReportRequest,
    db: Session = Depends(get_db),  # noqa: B008
    current_user: User = Depends(get_current_user),  # noqa: B008
) -> dict[str, str]:
    post = db.get(CommunityPost, post_id)
    if post is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post not found.",
        )
    existing = db.scalar(
        select(CommunityReport).where(
            CommunityReport.post_id == post_id,
            CommunityReport.reporter_id == current_user.id,
        )
    )
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="You have already reported this post.",
        )
    db.add(
        CommunityReport(
            post_id=post_id,
            reporter_id=current_user.id,
            reason=payload.reason.strip(),
        )
    )
    db.commit()
    return {"detail": "Report submitted for moderator review."}
