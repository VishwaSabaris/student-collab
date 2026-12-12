from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user, get_db
from app.models.user import User
from app.schemas.team import TeamCreate, TeamListResponse, TeamResponse, TeamUpdate
from app.services import team_service

router = APIRouter(prefix="/api/v1/teams", tags=["Teams"])


@router.post("", response_model=TeamResponse, status_code=status.HTTP_201_CREATED)
def create_team(
    payload: TeamCreate,
    db: Session = Depends(get_db),  # noqa: B008
    current_user: User = Depends(get_current_user),  # noqa: B008
) -> TeamResponse:
    return team_service.create_team(db, payload, current_user)


@router.get("", response_model=TeamListResponse)
def list_teams(
    hackathon_id: UUID | None = Query(default=None),  # noqa: B008
    mine: bool = Query(default=False),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),  # noqa: B008
    current_user: User = Depends(get_current_user),  # noqa: B008
) -> TeamListResponse:
    items, total = team_service.list_teams(
        db,
        current_user_id=current_user.id,
        hackathon_id=hackathon_id,
        mine=mine,
        limit=limit,
        offset=offset,
    )
    return TeamListResponse(items=items, total=total, limit=limit, offset=offset)


@router.get("/{team_id}", response_model=TeamResponse)
def get_team(
    team_id: UUID,
    db: Session = Depends(get_db),  # noqa: B008
    _current_user: User = Depends(get_current_user),  # noqa: B008
) -> TeamResponse:
    return team_service.get_team_detail(db, team_id)


@router.patch("/{team_id}", response_model=TeamResponse)
def update_team(
    team_id: UUID,
    payload: TeamUpdate,
    db: Session = Depends(get_db),  # noqa: B008
    current_user: User = Depends(get_current_user),  # noqa: B008
) -> TeamResponse:
    return team_service.update_team(db, team_id, payload, current_user)


@router.delete("/{team_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_team(
    team_id: UUID,
    db: Session = Depends(get_db),  # noqa: B008
    current_user: User = Depends(get_current_user),  # noqa: B008
) -> Response:
    team_service.delete_team(db, team_id, current_user)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{team_id}/join", response_model=TeamResponse)
def join_team(
    team_id: UUID,
    db: Session = Depends(get_db),  # noqa: B008
    current_user: User = Depends(get_current_user),  # noqa: B008
) -> TeamResponse:
    return team_service.join_team(db, team_id, current_user)


@router.post("/{team_id}/leave")
def leave_team(
    team_id: UUID,
    db: Session = Depends(get_db),  # noqa: B008
    current_user: User = Depends(get_current_user),  # noqa: B008
) -> dict[str, str]:
    return team_service.leave_team(db, team_id, current_user)
