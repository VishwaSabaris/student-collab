
from datetime import UTC, datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_admin, get_db
from app.models.hackathon import Hackathon
from app.models.user import User
from app.schemas.hackathon import (
    HackathonCreate,
    HackathonListResponse,
    HackathonResponse,
    HackathonUpdate,
)

router = APIRouter(prefix="/api/v1/hackathons", tags=["Hackathons"])


def get_hackathon_or_404(db: Session, hackathon_id: UUID) -> Hackathon:
    hackathon = db.get(Hackathon, hackathon_id)

    if hackathon is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Hackathon not found.",
        )

    return hackathon


def commit_or_conflict(db: Session) -> None:
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A hackathon with conflicting data already exists.",
        ) from None


def validate_event_dates(
    event_start: datetime | None,
    event_end: datetime | None,
) -> None:
    if event_start is None or event_end is None:
        return

    def comparable_datetime(value: datetime) -> datetime:
        # SQLite may return timezone-aware database values as naive.
        # Treat naive timestamps as UTC for consistent comparison.
        if value.tzinfo is None or value.utcoffset() is None:
            return value.replace(tzinfo=UTC)

        return value.astimezone(UTC)

    start = comparable_datetime(event_start)
    end = comparable_datetime(event_end)

    if end < start:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Event end cannot be before event start.",
        )


@router.get("", response_model=HackathonListResponse)
def list_hackathons(
    search: str | None = Query(default=None, min_length=1, max_length=200),
    platform: str | None = Query(default=None),
    mode: str | None = Query(default=None),
    deadline_before: datetime | None = None,
    upcoming_only: bool = Query(default=False),
    sort_by: str = Query(default="deadline"),
    sort_order: str = Query(default="asc"),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),  # noqa: B008
) -> HackathonListResponse:
    if platform is not None:
        platform = platform.strip().lower()
        if platform not in {"devpost", "unstop", "other", "manual"}:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Unsupported platform filter.",
            )

    if mode is not None:
        mode = mode.strip().lower()
        if mode not in {"online", "offline", "hybrid", "unknown"}:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Unsupported mode filter.",
            )

    if sort_by not in {"deadline", "title", "created_at"}:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="sort_by must be deadline, title, or created_at.",
        )

    if sort_order not in {"asc", "desc"}:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="sort_order must be asc or desc.",
        )

    statement = select(Hackathon).where(Hackathon.status == "published")

    if search:
        term = f"%{search.strip()}%"
        statement = statement.where(
            or_(
                Hackathon.title.ilike(term),
                Hackathon.description.ilike(term),
            )
        )

    if platform is not None:
        statement = statement.where(Hackathon.platform == platform)

    if mode is not None:
        statement = statement.where(Hackathon.mode == mode)

    if deadline_before is not None:
        statement = statement.where(
            Hackathon.registration_deadline <= deadline_before
        )

    if upcoming_only:
        statement = statement.where(
            Hackathon.registration_deadline >= datetime.now(UTC)
        )

    count_statement = select(func.count()).select_from(
        statement.order_by(None).subquery()
    )
    total = db.scalar(count_statement) or 0

    sort_column = {
        "deadline": Hackathon.registration_deadline,
        "title": Hackathon.title,
        "created_at": Hackathon.created_at,
    }[sort_by]

    sort_expression = (
        sort_column.asc() if sort_order == "asc" else sort_column.desc()
    )

    if sort_by == "deadline":
        statement = statement.order_by(
            sort_column.is_(None).asc(),
            sort_expression,
            Hackathon.id.asc(),
        )
    else:
        statement = statement.order_by(sort_expression, Hackathon.id.asc())

    items = list(db.scalars(statement.limit(limit).offset(offset)).all())

    return HackathonListResponse(
        items=items,
        total=total,
        limit=limit,
        offset=offset,
    )


@router.post(
    "",
    response_model=HackathonResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_hackathon(
    payload: HackathonCreate,
    db: Session = Depends(get_db),  # noqa: B008
    admin: User = Depends(get_current_admin),  # noqa: B008
) -> Hackathon:
    data = payload.model_dump()

    for field in ("source_url", "application_url"):
        if data.get(field) is not None:
            data[field] = str(data[field])

    validate_event_dates(
        data.get("event_start"),
        data.get("event_end"),
    )

    hackathon = Hackathon(
        **data,
        status="draft",
        created_by=admin.id,
    )

    db.add(hackathon)
    commit_or_conflict(db)
    db.refresh(hackathon)

    return hackathon


@router.patch("/{hackathon_id}", response_model=HackathonResponse)
def update_hackathon(
    hackathon_id: UUID,
    payload: HackathonUpdate,
    db: Session = Depends(get_db),  # noqa: B008
    _admin: User = Depends(get_current_admin),  # noqa: B008
) -> Hackathon:
    data = payload.model_dump(exclude_unset=True)

    if not data:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Provide at least one field to update.",
        )

    if "status" in data:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Use the publish or archive endpoint to change status.",
        )

    for field in ("title", "platform", "application_url", "mode"):
        if field in data and data[field] is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail=f"{field} cannot be null.",
            )

    for field in ("source_url", "application_url"):
        if data.get(field) is not None:
            data[field] = str(data[field])

    hackathon = get_hackathon_or_404(db, hackathon_id)

    event_start = data.get("event_start", hackathon.event_start)
    event_end = data.get("event_end", hackathon.event_end)

    validate_event_dates(event_start, event_end)

    for field, value in data.items():
        setattr(hackathon, field, value)

    commit_or_conflict(db)
    db.refresh(hackathon)

    return hackathon


@router.patch(
    "/{hackathon_id}/publish",
    response_model=HackathonResponse,
)
def publish_hackathon(
    hackathon_id: UUID,
    db: Session = Depends(get_db),  # noqa: B008
    _admin: User = Depends(get_current_admin),  # noqa: B008
) -> Hackathon:
    hackathon = get_hackathon_or_404(db, hackathon_id)

    if hackathon.status == "archived":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An archived hackathon cannot be published.",
        )

    hackathon.status = "published"

    commit_or_conflict(db)
    db.refresh(hackathon)

    return hackathon


@router.patch(
    "/{hackathon_id}/archive",
    response_model=HackathonResponse,
)
def archive_hackathon(
    hackathon_id: UUID,
    db: Session = Depends(get_db),  # noqa: B008
    _admin: User = Depends(get_current_admin),  # noqa: B008
) -> Hackathon:
    hackathon = get_hackathon_or_404(db, hackathon_id)
    hackathon.status = "archived"

    commit_or_conflict(db)
    db.refresh(hackathon)

    return hackathon


@router.delete(
    "/{hackathon_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_hackathon(
    hackathon_id: UUID,
    db: Session = Depends(get_db),  # noqa: B008
    _admin: User = Depends(get_current_admin),  # noqa: B008
) -> Response:
    hackathon = get_hackathon_or_404(db, hackathon_id)

    db.delete(hackathon)
    commit_or_conflict(db)

    return Response(status_code=status.HTTP_204_NO_CONTENT)
