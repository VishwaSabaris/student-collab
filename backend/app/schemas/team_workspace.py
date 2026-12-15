from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field


class TeamMessageCreate(BaseModel):
    content: str = Field(min_length=1, max_length=2000)


class TeamMessageResponse(BaseModel):
    id: UUID
    team_id: UUID
    sender_id: UUID
    sender_name: str
    content: str
    created_at: datetime


class ProjectIdeaCreate(BaseModel):
    title: str = Field(min_length=2, max_length=150)
    description: str = Field(min_length=2, max_length=4000)
    tech_stack: str | None = Field(default=None, max_length=500)
    status: Literal["proposed", "selected", "archived"] = "proposed"


class ProjectIdeaUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=150)
    description: str | None = Field(default=None, min_length=2, max_length=4000)
    tech_stack: str | None = Field(default=None, max_length=500)
    status: Literal["proposed", "selected", "archived"] | None = None


class ProjectIdeaResponse(BaseModel):
    id: UUID
    team_id: UUID
    creator_id: UUID
    creator_name: str
    title: str
    description: str
    tech_stack: str | None = None
    status: str
    created_at: datetime
    updated_at: datetime
