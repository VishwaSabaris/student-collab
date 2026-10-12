from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class LearningInterestCreate(BaseModel):
    topic: str = Field(min_length=1, max_length=100)
    status: str = "interested"

    @field_validator("topic")
    @classmethod
    def normalize_topic(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Topic cannot be blank.")
        return value

    @field_validator("status")
    @classmethod
    def validate_status(cls, value: str) -> str:
        if value not in {"learning", "interested", "comfortable"}:
            raise ValueError(
                "Status must be 'learning', 'interested', or 'comfortable'."
            )
        return value


class LearningInterestUpdate(BaseModel):
    topic: str | None = Field(default=None, min_length=1, max_length=100)
    status: str | None = None

    @field_validator("topic")
    @classmethod
    def normalize_topic(cls, value: str | None) -> str | None:
        if value is None:
            return value
        value = value.strip()
        if not value:
            raise ValueError("Topic cannot be blank.")
        return value

    @field_validator("status")
    @classmethod
    def validate_status(cls, value: str | None) -> str | None:
        if value is not None and value not in {
            "learning",
            "interested",
            "comfortable",
        }:
            raise ValueError(
                "Status must be 'learning', 'interested', or 'comfortable'."
            )
        return value


class LearningInterestResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    topic: str
    status: str
    created_at: datetime
    updated_at: datetime
