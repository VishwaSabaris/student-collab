from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, field_validator


class ProjectCreate(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    description: str = Field(min_length=1, max_length=5000)
    technologies: str = Field(min_length=1, max_length=500)
    github_url: HttpUrl | None = None
    live_url: HttpUrl | None = None

    @field_validator("title", "description", "technologies")
    @classmethod
    def strip_required_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("This field cannot be blank.")
        return value

    @field_validator("github_url", "live_url")
    @classmethod
    def normalize_urls(cls, value: HttpUrl | None) -> str | None:
        return str(value) if value is not None else None


class ProjectUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=120)
    description: str | None = Field(default=None, min_length=1, max_length=5000)
    technologies: str | None = Field(default=None, min_length=1, max_length=500)
    github_url: HttpUrl | None = None
    live_url: HttpUrl | None = None

    @field_validator("title", "description", "technologies")
    @classmethod
    def strip_optional_text(cls, value: str | None) -> str | None:
        if value is None:
            return value
        value = value.strip()
        if not value:
            raise ValueError("This field cannot be blank.")
        return value

    @field_validator("github_url", "live_url")
    @classmethod
    def normalize_urls(cls, value: HttpUrl | None) -> str | None:
        return str(value) if value is not None else None


class ProjectResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    title: str
    description: str
    technologies: str
    github_url: str | None
    live_url: str | None
    created_at: datetime
    updated_at: datetime
