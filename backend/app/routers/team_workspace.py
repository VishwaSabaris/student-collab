from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user, get_db
from app.models.student_profile import StudentProfile
from app.models.team import Team, TeamMember
from app.models.team_workspace import ProjectIdea, TeamMessage
from app.models.user import User
from app.schemas.team_workspace import (
    ProjectIdeaCreate,
    ProjectIdeaResponse,
    ProjectIdeaUpdate,
    TeamMessageCreate,
    TeamMessageResponse,
)
from app.services import notification_service

router = APIRouter(prefix="/api/v1/teams/{team_id}", tags=["Team Workspace"])


def _require_team_member(db: Session, team_id: UUID, user_id: UUID) -> Team:
    team = db.get(Team, team_id)
    if team is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Team not found.",
        )
    membership = db.scalar(
        select(TeamMember).where(
            TeamMember.team_id == team_id,
            TeamMember.user_id == user_id,
        )
    )
    if membership is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only team members can access this team's workspace.",
        )
    return team


def _resolve_names(db: Session, user_ids: list[UUID]) -> dict[UUID, str]:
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


@router.get("/messages", response_model=list[TeamMessageResponse])
def list_messages(
    team_id: UUID,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),  # noqa: B008
    current_user: User = Depends(get_current_user),  # noqa: B008
) -> list[TeamMessageResponse]:
    _require_team_member(db, team_id, current_user.id)
    rows = list(
        db.scalars(
            select(TeamMessage)
            .where(TeamMessage.team_id == team_id)
            .order_by(TeamMessage.created_at.asc())
            .limit(limit)
            .offset(offset)
        ).all()
    )
    names = _resolve_names(db, list({m.sender_id for m in rows}))
    return [
        TeamMessageResponse(
            id=m.id,
            team_id=m.team_id,
            sender_id=m.sender_id,
            sender_name=names.get(m.sender_id, "Student"),
            content=m.content,
            created_at=m.created_at,
        )
        for m in rows
    ]


@router.post(
    "/messages",
    response_model=TeamMessageResponse,
    status_code=status.HTTP_201_CREATED,
)
def send_message(
    team_id: UUID,
    payload: TeamMessageCreate,
    db: Session = Depends(get_db),  # noqa: B008
    current_user: User = Depends(get_current_user),  # noqa: B008
) -> TeamMessageResponse:
    _require_team_member(db, team_id, current_user.id)
    content = payload.content.strip()
    if not content:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Message content cannot be blank.",
        )

    msg = TeamMessage(
        team_id=team_id,
        sender_id=current_user.id,
        content=content,
    )
    db.add(msg)
    db.flush()

    names = _resolve_names(db, [current_user.id])
    sender_name = names.get(current_user.id, "Student")
    other_member_ids = db.scalars(
        select(TeamMember.user_id).where(
            TeamMember.team_id == team_id,
            TeamMember.user_id != current_user.id,
        )
    ).all()
    for uid in other_member_ids:
        notification_service.create_notification(
            db=db,
            recipient_id=uid,
            notification_type="team_message",
            title=f"New message from {sender_name}",
            message=content[:180],
            resource_type="team",
            resource_id=team_id,
        )

    db.commit()
    db.refresh(msg)

    return TeamMessageResponse(
        id=msg.id,
        team_id=msg.team_id,
        sender_id=msg.sender_id,
        sender_name=sender_name,
        content=msg.content,
        created_at=msg.created_at,
    )


@router.get("/ideas", response_model=list[ProjectIdeaResponse])
def list_ideas(
    team_id: UUID,
    db: Session = Depends(get_db),  # noqa: B008
    current_user: User = Depends(get_current_user),  # noqa: B008
) -> list[ProjectIdeaResponse]:
    _require_team_member(db, team_id, current_user.id)
    rows = list(
        db.scalars(
            select(ProjectIdea)
            .where(ProjectIdea.team_id == team_id)
            .order_by(ProjectIdea.created_at.desc())
        ).all()
    )
    names = _resolve_names(db, list({idea.creator_id for idea in rows}))
    return [
        ProjectIdeaResponse(
            id=idea.id,
            team_id=idea.team_id,
            creator_id=idea.creator_id,
            creator_name=names.get(idea.creator_id, "Student"),
            title=idea.title,
            description=idea.description,
            tech_stack=idea.tech_stack,
            status=idea.status,
            created_at=idea.created_at,
            updated_at=idea.updated_at,
        )
        for idea in rows
    ]


@router.post(
    "/ideas",
    response_model=ProjectIdeaResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_idea(
    team_id: UUID,
    payload: ProjectIdeaCreate,
    db: Session = Depends(get_db),  # noqa: B008
    current_user: User = Depends(get_current_user),  # noqa: B008
) -> ProjectIdeaResponse:
    _require_team_member(db, team_id, current_user.id)
    idea = ProjectIdea(
        team_id=team_id,
        creator_id=current_user.id,
        title=payload.title.strip(),
        description=payload.description.strip(),
        tech_stack=payload.tech_stack.strip() if payload.tech_stack else None,
        status=payload.status,
    )
    db.add(idea)
    db.commit()
    db.refresh(idea)

    names = _resolve_names(db, [current_user.id])
    return ProjectIdeaResponse(
        id=idea.id,
        team_id=idea.team_id,
        creator_id=idea.creator_id,
        creator_name=names.get(current_user.id, "Student"),
        title=idea.title,
        description=idea.description,
        tech_stack=idea.tech_stack,
        status=idea.status,
        created_at=idea.created_at,
        updated_at=idea.updated_at,
    )


@router.patch("/ideas/{idea_id}", response_model=ProjectIdeaResponse)
def update_idea(
    team_id: UUID,
    idea_id: UUID,
    payload: ProjectIdeaUpdate,
    db: Session = Depends(get_db),  # noqa: B008
    current_user: User = Depends(get_current_user),  # noqa: B008
) -> ProjectIdeaResponse:
    team = _require_team_member(db, team_id, current_user.id)
    idea = db.scalar(
        select(ProjectIdea).where(
            ProjectIdea.id == idea_id,
            ProjectIdea.team_id == team_id,
        )
    )
    if idea is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project idea not found.",
        )

    if idea.creator_id != current_user.id and team.owner_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the idea creator or team owner can update this idea.",
        )

    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Provide at least one field to update.",
        )
    for field in ("title", "description", "status"):
        if field in updates and updates[field] is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail=f"{field} cannot be null.",
            )

    if "title" in updates:
        updates["title"] = updates["title"].strip()
    if "description" in updates:
        updates["description"] = updates["description"].strip()
    if "tech_stack" in updates and updates["tech_stack"] is not None:
        updates["tech_stack"] = updates["tech_stack"].strip() or None

    for field, value in updates.items():
        setattr(idea, field, value)

    db.commit()
    db.refresh(idea)

    names = _resolve_names(db, [idea.creator_id])
    return ProjectIdeaResponse(
        id=idea.id,
        team_id=idea.team_id,
        creator_id=idea.creator_id,
        creator_name=names.get(idea.creator_id, "Student"),
        title=idea.title,
        description=idea.description,
        tech_stack=idea.tech_stack,
        status=idea.status,
        created_at=idea.created_at,
        updated_at=idea.updated_at,
    )


@router.delete("/ideas/{idea_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_idea(
    team_id: UUID,
    idea_id: UUID,
    db: Session = Depends(get_db),  # noqa: B008
    current_user: User = Depends(get_current_user),  # noqa: B008
) -> Response:
    team = _require_team_member(db, team_id, current_user.id)
    idea = db.scalar(
        select(ProjectIdea).where(
            ProjectIdea.id == idea_id,
            ProjectIdea.team_id == team_id,
        )
    )
    if idea is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project idea not found.",
        )

    if idea.creator_id != current_user.id and team.owner_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the idea creator or team owner can delete this idea.",
        )

    db.delete(idea)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
