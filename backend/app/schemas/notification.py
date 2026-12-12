from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class NotificationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    recipient_id: UUID
    notification_type: str
    title: str
    message: str
    resource_type: str | None = None
    resource_id: UUID | None = None
    is_read: bool
    read_at: datetime | None = None
    created_at: datetime


class NotificationListResponse(BaseModel):
    items: list[NotificationResponse]
    total: int
    unread_count: int
    limit: int
    offset: int


class NotificationPreferenceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: UUID
    team_events: bool
    community_events: bool
    hackathon_deadlines: bool
    recommendations: bool
    updated_at: datetime


class NotificationPreferenceUpdate(BaseModel):
    team_events: bool | None = None
    community_events: bool | None = None
    hackathon_deadlines: bool | None = None
    recommendations: bool | None = None
