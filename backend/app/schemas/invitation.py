from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class InvitationCreate(BaseModel):
    team_id: UUID
    invitee_id: UUID
    message: str | None = Field(default=None, max_length=500)


class InvitationResponse(BaseModel):
    id: UUID
    team_id: UUID
    team_name: str
    hackathon_id: UUID
    hackathon_title: str | None = None
    inviter_id: UUID
    inviter_name: str
    invitee_id: UUID
    invitee_name: str
    status: str
    message: str | None = None
    expires_at: datetime | None = None
    responded_at: datetime | None = None
    created_at: datetime
    updated_at: datetime
