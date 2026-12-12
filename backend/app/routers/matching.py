from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user, get_db
from app.models.user import User
from app.schemas.matching import TeammateRecommendationListResponse
from app.services.matching_service import recommend_teammates

router = APIRouter(prefix="/api/v1/matching", tags=["Matching"])


@router.get("/recommendations", response_model=TeammateRecommendationListResponse)
def get_teammate_recommendations(
    team_id: UUID | None = Query(default=None),  # noqa: B008
    domain: str | None = Query(default=None, max_length=40),
    department: str | None = Query(default=None, max_length=120),
    skill: str | None = Query(default=None, max_length=80),
    limit: int = Query(default=12, ge=1, le=50),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),  # noqa: B008
    current_user: User = Depends(get_current_user),  # noqa: B008
) -> TeammateRecommendationListResponse:
    return recommend_teammates(
        db=db,
        current_user=current_user,
        team_id=team_id,
        domain=domain,
        department=department,
        skill=skill,
        limit=limit,
        offset=offset,
    )
