from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user, get_db
from app.models.user import User
from app.schemas.invitation import InvitationCreate, InvitationResponse
from app.services import invitation_service

router = APIRouter(prefix="/api/v1/invitations", tags=["Invitations"])


@router.post(
    "",
    response_model=InvitationResponse,
    status_code=status.HTTP_201_CREATED,
)
def send_invitation(
    payload: InvitationCreate,
    db: Session = Depends(get_db),  # noqa: B008
    current_user: User = Depends(get_current_user),  # noqa: B008
) -> InvitationResponse:
    return invitation_service.send_invitation(db, payload, current_user)


@router.get("/received", response_model=list[InvitationResponse])
def list_received_invitations(
    db: Session = Depends(get_db),  # noqa: B008
    current_user: User = Depends(get_current_user),  # noqa: B008
) -> list[InvitationResponse]:
    return invitation_service.list_received(db, current_user.id)


@router.get("/sent", response_model=list[InvitationResponse])
def list_sent_invitations(
    db: Session = Depends(get_db),  # noqa: B008
    current_user: User = Depends(get_current_user),  # noqa: B008
) -> list[InvitationResponse]:
    return invitation_service.list_sent(db, current_user.id)


@router.post("/{invitation_id}/accept", response_model=InvitationResponse)
def accept_invitation(
    invitation_id: UUID,
    db: Session = Depends(get_db),  # noqa: B008
    current_user: User = Depends(get_current_user),  # noqa: B008
) -> InvitationResponse:
    return invitation_service.accept_invitation(db, invitation_id, current_user)


@router.post("/{invitation_id}/reject", response_model=InvitationResponse)
def reject_invitation(
    invitation_id: UUID,
    db: Session = Depends(get_db),  # noqa: B008
    current_user: User = Depends(get_current_user),  # noqa: B008
) -> InvitationResponse:
    return invitation_service.reject_invitation(db, invitation_id, current_user)


@router.post("/{invitation_id}/cancel", response_model=InvitationResponse)
def cancel_invitation(
    invitation_id: UUID,
    db: Session = Depends(get_db),  # noqa: B008
    current_user: User = Depends(get_current_user),  # noqa: B008
) -> InvitationResponse:
    return invitation_service.cancel_invitation(db, invitation_id, current_user)
