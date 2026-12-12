from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.models.hackathon import Hackathon
from app.models.notification import Notification, NotificationPreference
from app.models.team import Team, TeamMember

TEAM_TYPES = {
    "team_invitation",
    "invitation_accepted",
    "invitation_rejected",
    "team_update",
    "team_message",
}
COMMUNITY_TYPES = {"community_comment", "community_reaction"}


def get_or_create_preferences(db: Session, user_id: UUID) -> NotificationPreference:
    prefs = db.get(NotificationPreference, user_id)
    if prefs is None:
        prefs = NotificationPreference(user_id=user_id)
        db.add(prefs)
        db.flush()
    return prefs


def is_type_enabled(prefs: NotificationPreference, notification_type: str) -> bool:
    if notification_type in TEAM_TYPES:
        return prefs.team_events
    if notification_type in COMMUNITY_TYPES:
        return prefs.community_events
    if notification_type == "hackathon_deadline":
        return prefs.hackathon_deadlines
    if notification_type == "teammate_recommendation":
        return prefs.recommendations
    return True


def create_notification(
    db: Session,
    recipient_id: UUID,
    notification_type: str,
    title: str,
    message: str,
    resource_type: str | None = None,
    resource_id: UUID | None = None,
    dedupe_key: str | None = None,
) -> Notification | None:
    prefs = get_or_create_preferences(db, recipient_id)
    if not is_type_enabled(prefs, notification_type):
        return None

    if dedupe_key:
        existing = db.scalar(
            select(Notification).where(
                Notification.recipient_id == recipient_id,
                Notification.dedupe_key == dedupe_key,
            )
        )
        if existing is not None:
            return None

    item = Notification(
        recipient_id=recipient_id,
        notification_type=notification_type,
        title=title[:200],
        message=message,
        resource_type=resource_type,
        resource_id=resource_id,
        dedupe_key=dedupe_key,
    )
    db.add(item)
    db.flush()
    return item


def unread_count(db: Session, user_id: UUID) -> int:
    return (
        db.scalar(
            select(func.count())
            .select_from(Notification)
            .where(
                Notification.recipient_id == user_id,
                Notification.is_read.is_(False),
            )
        )
        or 0
    )


def mark_all_read(db: Session, user_id: UUID) -> int:
    now = datetime.now(UTC)
    result = db.execute(
        update(Notification)
        .where(
            Notification.recipient_id == user_id,
            Notification.is_read.is_(False),
        )
        .values(is_read=True, read_at=now)
    )
    db.commit()
    return int(result.rowcount or 0)


def dispatch_deadline_reminders(db: Session, hours_ahead: int = 48) -> int:
    """Create non-duplicate deadline reminder notifications for team members."""
    now = datetime.now(UTC)
    cutoff = now + timedelta(hours=hours_ahead)
    upcoming = list(
        db.scalars(
            select(Hackathon).where(
                Hackathon.status == "published",
                Hackathon.registration_deadline.is_not(None),
                Hackathon.registration_deadline >= now,
                Hackathon.registration_deadline <= cutoff,
            )
        ).all()
    )
    created = 0
    for hack in upcoming:
        member_ids = set(
            db.scalars(
                select(TeamMember.user_id)
                .join(Team, Team.id == TeamMember.team_id)
                .where(Team.hackathon_id == hack.id)
            ).all()
        )
        for uid in member_ids:
            notif = create_notification(
                db=db,
                recipient_id=uid,
                notification_type="hackathon_deadline",
                title=f"Deadline approaching: {hack.title}",
                message=(
                    f"Registration for {hack.title} closes within {hours_ahead} hours."
                ),
                resource_type="hackathon",
                resource_id=hack.id,
                dedupe_key=f"deadline:{hack.id}",
            )
            if notif is not None:
                created += 1
    db.commit()
    return created
