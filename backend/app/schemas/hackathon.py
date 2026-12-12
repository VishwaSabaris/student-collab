from datetime import datetime
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    HttpUrl,
    field_validator,
    model_validator,
)

PLATFORMS = {"devpost", "unstop", "other", "manual"}
MODES = {"online", "offline", "hybrid", "unknown"}
STATUSES = {"draft", "published", "archived"}


class HackathonCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=10000)
    platform: str = "manual"
    source_url: HttpUrl | None = None
    application_url: HttpUrl
    registration_deadline: datetime | None = None
    event_start: datetime | None = None
    event_end: datetime | None = None
    mode: str = "unknown"
    domain: str | None = Field(default=None, max_length=80)
    category: str | None = Field(default=None, max_length=80)
    eligibility: str | None = Field(default=None, max_length=120)
    is_free: bool | None = None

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

    @model_validator(mode="after")
    def validate_event_dates(self):
        if self.event_start is not None and self.event_end is not None:
            try:
                if self.event_end < self.event_start:
                    raise ValueError("Event end cannot be before event start.")
            except TypeError as exc:
                raise ValueError(
                    "Event start and end must use compatible timezones."
                ) from exc

        return self


class HackathonUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=10000)
    platform: str | None = None
    source_url: HttpUrl | None = None
    application_url: HttpUrl | None = None
    registration_deadline: datetime | None = None
    event_start: datetime | None = None
    event_end: datetime | None = None
    mode: str | None = None
    domain: str | None = Field(default=None, max_length=80)
    category: str | None = Field(default=None, max_length=80)
    eligibility: str | None = Field(default=None, max_length=120)
    is_free: bool | None = None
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
    domain: str | None = None
    category: str | None = None
    eligibility: str | None = None
    is_free: bool | None = None
    status: str
    created_by: UUID | None
    created_at: datetime
    updated_at: datetime


class RecommendedHackathonResponse(HackathonResponse):
    recommendation_reason: str
    match_score: int


class HackathonListResponse(BaseModel):
    items: list[HackathonResponse]
    total: int
    limit: int
    offset: int
