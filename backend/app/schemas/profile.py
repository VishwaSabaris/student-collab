from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, HttpUrl


class ProfileCreate(BaseModel):
    user_id: UUID
    full_name: str = Field(min_length=1, max_length=150)
    college: str | None = Field(default=None, max_length=200)
    department: str | None = Field(default=None, max_length=150)
    year_of_study: int | None = Field(default=None, ge=1, le=10)
    bio: str | None = Field(default=None, max_length=5000)
    github_url: HttpUrl | None = None
    linkedin_url: HttpUrl | None = None


class ProfileUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=1, max_length=150)
    college: str | None = Field(default=None, max_length=200)
    department: str | None = Field(default=None, max_length=150)
    year_of_study: int | None = Field(default=None, ge=1, le=10)
    bio: str | None = Field(default=None, max_length=5000)
    github_url: HttpUrl | None = None
    linkedin_url: HttpUrl | None = None


class ProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: UUID
    full_name: str
    college: str | None
    department: str | None
    year_of_study: int | None
    bio: str | None
    github_url: str | None
    linkedin_url: str | None
    created_at: datetime
    updated_at: datetime
