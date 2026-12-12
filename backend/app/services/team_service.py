from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.hackathon import Hackathon
from app.models.student_profile import StudentProfile
from app.models.student_skill import StudentSkill
from app.models.team import Team, TeamMember
from app.models.user import User
from app.schemas.team import TeamCreate, TeamMemberResponse, TeamResponse, TeamUpdate
from app.services import notification_service


def _build_team_responses(db: Session, teams: list[Team]) -> list[TeamResponse]:
    if not teams:
        return []

    team_ids = [t.id for t in teams]
    hackathon_ids = list({t.hackathon_id for t in teams})

    hackathons = db.scalars(
        select(Hackathon).where(Hackathon.id.in_(hackathon_ids))
    ).all()
    hackathon_titles = {h.id: h.title for h in hackathons}

    members = db.scalars(
        select(TeamMember)
        .where(TeamMember.team_id.in_(team_ids))
        .order_by(TeamMember.joined_at.asc())
    ).all()

    user_ids = list({m.user_id for m in members})
    profiles: dict[UUID, StudentProfile] = {}
    users_by_id: dict[UUID, User] = {}
    skills_by_user: dict[UUID, list[str]] = {}

    if user_ids:
        for p in db.scalars(
            select(StudentProfile).where(StudentProfile.user_id.in_(user_ids))
        ).all():
            profiles[p.user_id] = p

        for u in db.scalars(select(User).where(User.id.in_(user_ids))).all():
            users_by_id[u.id] = u

        for s in db.scalars(
            select(StudentSkill)
            .where(StudentSkill.user_id.in_(user_ids))
            .order_by(StudentSkill.name.asc())
        ).all():
            skills_by_user.setdefault(s.user_id, []).append(s.name)

    members_by_team: dict[UUID, list[TeamMemberResponse]] = {}
    for m in members:
        profile = profiles.get(m.user_id)
        user = users_by_id.get(m.user_id)
        fallback_name = user.email.split("@")[0] if user else "Student"
        members_by_team.setdefault(m.team_id, []).append(
            TeamMemberResponse(
                user_id=m.user_id,
                role=m.role,
                joined_at=m.joined_at,
                full_name=profile.full_name if profile else fallback_name,
                college=profile.college if profile else None,
                department=profile.department if profile else None,
                github_url=profile.github_url if profile else None,
                linkedin_url=profile.linkedin_url if profile else None,
                skills=skills_by_user.get(m.user_id, []),
            )
        )

    results: list[TeamResponse] = []
    for team in teams:
        team_members = members_by_team.get(team.id, [])
        results.append(
            TeamResponse(
                id=team.id,
                name=team.name,
                description=team.description,
                hackathon_id=team.hackathon_id,
                hackathon_title=hackathon_titles.get(team.hackathon_id),
                owner_id=team.owner_id,
                max_size=team.max_size,
                member_count=len(team_members),
                members=team_members,
                created_at=team.created_at,
                updated_at=team.updated_at,
            )
        )
    return results


def get_team_or_404(db: Session, team_id: UUID) -> Team:
    team = db.get(Team, team_id)
    if team is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Team not found.",
        )
    return team


def get_team_detail(db: Session, team_id: UUID) -> TeamResponse:
    team = get_team_or_404(db, team_id)
    return _build_team_responses(db, [team])[0]


def list_teams(
    db: Session,
    current_user_id: UUID,
    hackathon_id: UUID | None = None,
    mine: bool = False,
    limit: int = 20,
    offset: int = 0,
) -> tuple[list[TeamResponse], int]:
    statement = select(Team)
    if hackathon_id is not None:
        statement = statement.where(Team.hackathon_id == hackathon_id)
    if mine:
        my_team_ids = select(TeamMember.team_id).where(
            TeamMember.user_id == current_user_id
        )
        statement = statement.where(Team.id.in_(my_team_ids))

    total = (
        db.scalar(select(func.count()).select_from(statement.order_by(None).subquery()))
        or 0
    )

    teams = list(
        db.scalars(
            statement.order_by(Team.created_at.desc()).limit(limit).offset(offset)
        ).all()
    )
    return _build_team_responses(db, teams), total


def create_team(db: Session, payload: TeamCreate, owner: User) -> TeamResponse:
    hackathon = db.get(Hackathon, payload.hackathon_id)
    if hackathon is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Hackathon not found.",
        )

    team = Team(
        name=payload.name.strip(),
        description=payload.description.strip() if payload.description else None,
        hackathon_id=payload.hackathon_id,
        owner_id=owner.id,
        max_size=payload.max_size,
    )
    db.add(team)
    db.flush()

    member = TeamMember(
        team_id=team.id,
        user_id=owner.id,
        role="owner",
    )
    db.add(member)
    db.commit()
    db.refresh(team)

    return _build_team_responses(db, [team])[0]


def update_team(
    db: Session, team_id: UUID, payload: TeamUpdate, current_user: User
) -> TeamResponse:
    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Provide at least one field to update.",
        )

    team = get_team_or_404(db, team_id)
    if team.owner_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the team owner can update this team.",
        )

    if "name" in updates:
        if not updates["name"] or not updates["name"].strip():
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Team name cannot be empty.",
            )
        updates["name"] = updates["name"].strip()

    if "description" in updates and updates["description"] is not None:
        updates["description"] = updates["description"].strip() or None

    if "max_size" in updates:
        if updates["max_size"] is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="max_size cannot be null.",
            )
        member_count = (
            db.scalar(select(func.count()).where(TeamMember.team_id == team.id)) or 0
        )
        if updates["max_size"] < member_count:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    f"Cannot set max_size below current member count ({member_count})."
                ),
            )

    for field, value in updates.items():
        setattr(team, field, value)

    db.commit()
    db.refresh(team)
    return _build_team_responses(db, [team])[0]


def delete_team(db: Session, team_id: UUID, current_user: User) -> None:
    team = get_team_or_404(db, team_id)
    if team.owner_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the team owner can delete this team.",
        )
    db.delete(team)
    db.commit()


def join_team(db: Session, team_id: UUID, current_user: User) -> TeamResponse:
    """Join a team safely under concurrent requests using row-level locking."""
    team = db.scalar(select(Team).where(Team.id == team_id).with_for_update())
    if team is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Team not found.",
        )

    existing = db.scalar(
        select(TeamMember).where(
            TeamMember.team_id == team.id,
            TeamMember.user_id == current_user.id,
        )
    )
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="You are already a member of this team.",
        )

    current_count = (
        db.scalar(select(func.count()).where(TeamMember.team_id == team.id)) or 0
    )
    if current_count >= team.max_size:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This team has reached its maximum size.",
        )

    db.add(TeamMember(team_id=team.id, user_id=current_user.id, role="member"))
    try:
        notification_service.create_notification(
            db=db,
            recipient_id=team.owner_id,
            notification_type="team_update",
            title=f"New member joined {team.name}",
            message="A student joined your hackathon team.",
            resource_type="team",
            resource_id=team.id,
        )
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Could not join team due to a membership conflict.",
        ) from None

    return _build_team_responses(db, [team])[0]


def leave_team(db: Session, team_id: UUID, current_user: User) -> dict[str, str]:
    team = db.scalar(select(Team).where(Team.id == team_id).with_for_update())
    if team is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Team not found.",
        )

    membership = db.scalar(
        select(TeamMember).where(
            TeamMember.team_id == team.id,
            TeamMember.user_id == current_user.id,
        )
    )
    if membership is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="You are not a member of this team.",
        )

    is_owner = team.owner_id == current_user.id
    db.delete(membership)
    db.flush()

    if is_owner:
        next_member = db.scalar(
            select(TeamMember)
            .where(TeamMember.team_id == team.id)
            .order_by(TeamMember.joined_at.asc())
            .limit(1)
        )
        if next_member is None:
            db.delete(team)
            db.commit()
            return {"detail": "You left and the empty team was deleted."}

        next_member.role = "owner"
        team.owner_id = next_member.user_id

    db.commit()
    return {"detail": "You have left the team."}
