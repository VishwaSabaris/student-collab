from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class SkillCreate(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    category: str
    proficiency: str

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Skill name cannot be empty.")
        return value

    @field_validator("category")
    @classmethod
    def validate_category(cls, value: str) -> str:
        if value not in {"technical", "non_technical"}:
            raise ValueError(
                "Category must be 'technical' or 'non_technical'."
            )
        return value

    @field_validator("proficiency")
    @classmethod
    def validate_proficiency(cls, value: str) -> str:
        if value not in {"beginner", "intermediate", "advanced"}:
            raise ValueError(
                "Proficiency must be 'beginner', 'intermediate', or 'advanced'."
            )
        return value


class SkillUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=80)
    category: str | None = None
    proficiency: str | None = None

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: str | None) -> str | None:
        if value is None:
            return value
        value = value.strip()
        if not value:
            raise ValueError("Skill name cannot be empty.")
        return value

    @field_validator("category")
    @classmethod
    def validate_category(cls, value: str | None) -> str | None:
        if value is not None and value not in {"technical", "non_technical"}:
            raise ValueError(
                "Category must be 'technical' or 'non_technical'."
            )
        return value

    @field_validator("proficiency")
    @classmethod
    def validate_proficiency(cls, value: str | None) -> str | None:
        if value is not None and value not in {
            "beginner",
            "intermediate",
            "advanced",
        }:
            raise ValueError(
                "Proficiency must be 'beginner', 'intermediate', or 'advanced'."
            )
        return value


class SkillResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    name: str
    category: str
    proficiency: str
    created_at: datetime
    updated_at: datetime
