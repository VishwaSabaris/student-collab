from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class TeamCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    description: str | None = Field(default=None, max_length=2000)
    hackathon_id: UUID
    max_size: int = Field(default=4, ge=2, le=10)


class TeamUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    description: str | None = Field(default=None, max_length=2000)
    max_size: int | None = Field(default=None, ge=2, le=10)


class TeamMemberResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: UUID
    role: str
    joined_at: datetime
    full_name: str
    college: str | None = None
    department: str | None = None
    github_url: str | None = None
    linkedin_url: str | None = None
    skills: list[str] = Field(default_factory=list)


class TeamResponse(BaseModel):
    id: UUID
    name: str
    description: str | None = None
    hackathon_id: UUID
    hackathon_title: str | None = None
    owner_id: UUID
    max_size: int
    member_count: int
    members: list[TeamMemberResponse] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime


class TeamListResponse(BaseModel):
    items: list[TeamResponse]
    total: int
    limit: int
    offset: int
