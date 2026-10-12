from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, field_validator

PLATFORMS = {"devpost", "unstop", "other", "manual"}
MODES = {"online", "offline", "hybrid", "unknown"}
STATUSES = {"draft", "published", "archived"}


class HackathonCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=10000)
    platform: str = "manual"
    source_url: HttpUrl | None = None
    application_url: HttpUrl
    registration_deadline: datetime | None = None
    event_start: datetime | None = None
    event_end: datetime | None = None
    mode: str = "unknown"
    status: str = "draft"

    @field_validator("title")
    @classmethod
    def normalize_title(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Title cannot be blank.")
        return value

    @field_validator("description")
    @classmethod
    def normalize_description(cls, value: str | None) -> str | None:
        if value is None:
            return value
        value = value.strip()
        return value or None

    @field_validator("source_url", "application_url")
    @classmethod
    def normalize_urls(cls, value: HttpUrl | None) -> str | None:
        return str(value) if value is not None else None

    @field_validator("platform")
    @classmethod
    def validate_platform(cls, value: str) -> str:
        value = value.strip().lower()
        if value not in PLATFORMS:
            raise ValueError("Unsupported hackathon platform.")
        return value

    @field_validator("mode")
    @classmethod
    def validate_mode(cls, value: str) -> str:
        value = value.strip().lower()
        if value not in MODES:
            raise ValueError("Unsupported hackathon mode.")
        return value

    @field_validator("status")
    @classmethod
    def validate_status(cls, value: str) -> str:
        value = value.strip().lower()
        if value not in STATUSES:
            raise ValueError("Unsupported hackathon status.")
        return value


class HackathonUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=10000)
    platform: str | None = None
    source_url: HttpUrl | None = None
    application_url: HttpUrl | None = None
    registration_deadline: datetime | None = None
    event_start: datetime | None = None
    event_end: datetime | None = None
    mode: str | None = None
    status: str | None = None

    @field_validator("title")
    @classmethod
    def normalize_title(cls, value: str | None) -> str | None:
        if value is None:
            return value
        value = value.strip()
        if not value:
            raise ValueError("Title cannot be blank.")
        return value

    @field_validator("description")
    @classmethod
    def normalize_description(cls, value: str | None) -> str | None:
        if value is None:
            return value
        value = value.strip()
        return value or None

    @field_validator("source_url", "application_url")
    @classmethod
    def normalize_urls(cls, value: HttpUrl | None) -> str | None:
        return str(value) if value is not None else None

    @field_validator("platform")
    @classmethod
    def validate_platform(cls, value: str | None) -> str | None:
        if value is None:
            return value
        value = value.strip().lower()
        if value not in PLATFORMS:
            raise ValueError("Unsupported hackathon platform.")
        return value

    @field_validator("mode")
    @classmethod
    def validate_mode(cls, value: str | None) -> str | None:
        if value is None:
            return value
        value = value.strip().lower()
        if value not in MODES:
            raise ValueError("Unsupported hackathon mode.")
        return value

    @field_validator("status")
    @classmethod
    def validate_status(cls, value: str | None) -> str | None:
        if value is None:
            return value
        value = value.strip().lower()
        if value not in STATUSES:
            raise ValueError("Unsupported hackathon status.")
        return value


class HackathonResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    description: str | None
    platform: str
    source_url: str | None
    application_url: str
    registration_deadline: datetime | None
    event_start: datetime | None
    event_end: datetime | None
    mode: str
    status: str
    created_by: UUID | None
    created_at: datetime
    updated_at: datetime


class HackathonListResponse(BaseModel):
    items: list[HackathonResponse]
    total: int
    limit: int
    offset: int
