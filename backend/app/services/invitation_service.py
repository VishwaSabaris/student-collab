from datetime import UTC, datetime, timedelta
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.hackathon import Hackathon
from app.models.student_profile import StudentProfile
from app.models.team import Team, TeamMember
from app.models.team_invitation import TeamInvitation
from app.models.user import User
from app.schemas.invitation import InvitationCreate, InvitationResponse
from app.services import notification_service

INVITATION_TTL_DAYS = 7


def _hydrate_invitations(
    db: Session, invitations: list[TeamInvitation]
) -> list[InvitationResponse]:
    if not invitations:
        return []

    team_ids = list({inv.team_id for inv in invitations})
    user_ids = list(
        {inv.inviter_id for inv in invitations}
        | {inv.invitee_id for inv in invitations}
    )

    teams = {
        t.id: t for t in db.scalars(select(Team).where(Team.id.in_(team_ids))).all()
    }
    hackathon_ids = list({t.hackathon_id for t in teams.values()})
    hackathons = {
        h.id: h.title
        for h in db.scalars(
            select(Hackathon).where(Hackathon.id.in_(hackathon_ids))
        ).all()
    }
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

    def display_name(uid: UUID) -> str:
        return profiles.get(uid) or users.get(uid) or "Student"

    results: list[InvitationResponse] = []
    for inv in invitations:
        team = teams.get(inv.team_id)
        results.append(
            InvitationResponse(
                id=inv.id,
                team_id=inv.team_id,
                team_name=team.name if team else "Team",
                hackathon_id=team.hackathon_id if team else inv.team_id,
                hackathon_title=(hackathons.get(team.hackathon_id) if team else None),
                inviter_id=inv.inviter_id,
                inviter_name=display_name(inv.inviter_id),
                invitee_id=inv.invitee_id,
                invitee_name=display_name(inv.invitee_id),
                status=inv.status,
                message=inv.message,
                expires_at=inv.expires_at,
                responded_at=inv.responded_at,
                created_at=inv.created_at,
                updated_at=inv.updated_at,
            )
        )
    return results


def send_invitation(
    db: Session, payload: InvitationCreate, inviter: User
) -> InvitationResponse:
    if payload.invitee_id == inviter.id:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="You cannot invite yourself.",
        )

    team = db.get(Team, payload.team_id)
    if team is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Team not found.",
        )

    inviter_membership = db.scalar(
        select(TeamMember).where(
            TeamMember.team_id == team.id,
            TeamMember.user_id == inviter.id,
        )
    )
    if inviter_membership is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only team members can send invitations for this team.",
        )

    invitee = db.get(User, payload.invitee_id)
    if invitee is None or not invitee.is_active:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Target student not found.",
        )

    existing_member = db.scalar(
        select(TeamMember).where(
            TeamMember.team_id == team.id,
            TeamMember.user_id == payload.invitee_id,
        )
    )
    if existing_member is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This student is already a member of the team.",
        )

    member_count = (
        db.scalar(select(func.count()).where(TeamMember.team_id == team.id)) or 0
    )
    if member_count >= team.max_size:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Team has already reached its maximum size.",
        )

    invitation = TeamInvitation(
        team_id=team.id,
        inviter_id=inviter.id,
        invitee_id=payload.invitee_id,
        status="pending",
        message=payload.message.strip() if payload.message else None,
        expires_at=datetime.now(UTC) + timedelta(days=INVITATION_TTL_DAYS),
    )
    db.add(invitation)
    try:
        db.flush()
        notification_service.create_notification(
            db=db,
            recipient_id=payload.invitee_id,
            notification_type="team_invitation",
            title=f"Team invitation: {team.name}",
            message=f"You were invited to join {team.name}.",
            resource_type="invitation",
            resource_id=invitation.id,
        )
        db.commit()
        db.refresh(invitation)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A pending invitation already exists for this student and team.",
        ) from None

    return _hydrate_invitations(db, [invitation])[0]


def list_received(db: Session, user_id: UUID) -> list[InvitationResponse]:
    rows = list(
        db.scalars(
            select(TeamInvitation)
            .where(TeamInvitation.invitee_id == user_id)
            .order_by(TeamInvitation.created_at.desc())
        ).all()
    )
    return _hydrate_invitations(db, rows)


def list_sent(db: Session, user_id: UUID) -> list[InvitationResponse]:
    rows = list(
        db.scalars(
            select(TeamInvitation)
            .where(TeamInvitation.inviter_id == user_id)
            .order_by(TeamInvitation.created_at.desc())
        ).all()
    )
    return _hydrate_invitations(db, rows)


def _get_invitation_or_404(db: Session, invitation_id: UUID) -> TeamInvitation:
    inv = db.get(TeamInvitation, invitation_id)
    if inv is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invitation not found.",
        )
    return inv


def accept_invitation(
    db: Session, invitation_id: UUID, current_user: User
) -> InvitationResponse:
    inv = _get_invitation_or_404(db, invitation_id)

    if inv.invitee_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only accept invitations sent to you.",
        )

    if inv.status != "pending":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Invitation has already been {inv.status}.",
        )

    if inv.expires_at is not None:
        exp = (
            inv.expires_at.replace(tzinfo=UTC)
            if inv.expires_at.tzinfo is None
            else inv.expires_at
        )
        if exp < datetime.now(UTC):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This invitation has expired.",
            )

    team = db.scalar(select(Team).where(Team.id == inv.team_id).with_for_update())
    if team is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Team no longer exists.",
        )

    existing_member = db.scalar(
        select(TeamMember).where(
            TeamMember.team_id == team.id,
            TeamMember.user_id == current_user.id,
        )
    )
    if existing_member is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="You are already a member of this team.",
        )

    member_count = (
        db.scalar(select(func.count()).where(TeamMember.team_id == team.id)) or 0
    )
    if member_count >= team.max_size:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cannot accept invitation because the team is full.",
        )

    db.add(TeamMember(team_id=team.id, user_id=current_user.id, role="member"))
    inv.status = "accepted"
    inv.responded_at = datetime.now(UTC)

    try:
        notification_service.create_notification(
            db=db,
            recipient_id=inv.inviter_id,
            notification_type="invitation_accepted",
            title=f"Invitation accepted for {team.name}",
            message="Your team invitation was accepted.",
            resource_type="team",
            resource_id=team.id,
        )
        db.commit()
        db.refresh(inv)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Could not accept invitation due to a membership conflict.",
        ) from None

    return _hydrate_invitations(db, [inv])[0]


def reject_invitation(
    db: Session, invitation_id: UUID, current_user: User
) -> InvitationResponse:
    inv = _get_invitation_or_404(db, invitation_id)

    if inv.invitee_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only reject invitations sent to you.",
        )

    if inv.status != "pending":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Invitation has already been {inv.status}.",
        )

    inv.status = "rejected"
    inv.responded_at = datetime.now(UTC)
    notification_service.create_notification(
        db=db,
        recipient_id=inv.inviter_id,
        notification_type="invitation_rejected",
        title="Team invitation declined",
        message="A candidate declined your team invitation.",
        resource_type="team",
        resource_id=inv.team_id,
    )
    db.commit()
    db.refresh(inv)
    return _hydrate_invitations(db, [inv])[0]


def cancel_invitation(
    db: Session, invitation_id: UUID, current_user: User
) -> InvitationResponse:
    inv = _get_invitation_or_404(db, invitation_id)
    team = db.get(Team, inv.team_id)

    is_sender = inv.inviter_id == current_user.id
    is_owner = team is not None and team.owner_id == current_user.id
    if not (is_sender or is_owner):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the sender or team owner can cancel this invitation.",
        )

    if inv.status != "pending":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Invitation has already been {inv.status}.",
        )

    inv.status = "cancelled"
    inv.responded_at = datetime.now(UTC)
    db.commit()
    db.refresh(inv)
    return _hydrate_invitations(db, [inv])[0]
