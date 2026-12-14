from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, HttpUrl


class ProfileCreate(BaseModel):
    full_name: str = Field(min_length=1, max_length=150)
    headline: str | None = Field(default=None, max_length=200)
    avatar_url: HttpUrl | None = None
    cover_image_url: HttpUrl | None = None
    college: str | None = Field(default=None, max_length=200)
    department: str | None = Field(default=None, max_length=150)
    year_of_study: int | None = Field(default=None, ge=1, le=10)
    bio: str | None = Field(default=None, max_length=5000)
    certifications: str | None = Field(default=None, max_length=4000)
    achievements: str | None = Field(default=None, max_length=4000)
    hackathon_participation: str | None = Field(default=None, max_length=4000)
    github_url: HttpUrl | None = None
    linkedin_url: HttpUrl | None = None


class ProfileUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=1, max_length=150)
    headline: str | None = Field(default=None, max_length=200)
    avatar_url: HttpUrl | None = None
    cover_image_url: HttpUrl | None = None
    college: str | None = Field(default=None, max_length=200)
    department: str | None = Field(default=None, max_length=150)
    year_of_study: int | None = Field(default=None, ge=1, le=10)
    bio: str | None = Field(default=None, max_length=5000)
    certifications: str | None = Field(default=None, max_length=4000)
    achievements: str | None = Field(default=None, max_length=4000)
    hackathon_participation: str | None = Field(default=None, max_length=4000)
    github_url: HttpUrl | None = None
    linkedin_url: HttpUrl | None = None


class ProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: UUID
    full_name: str
    headline: str | None = None
    avatar_url: str | None = None
    cover_image_url: str | None = None
    college: str | None = None
    department: str | None = None
    year_of_study: int | None = None
    bio: str | None = None
    certifications: str | None = None
    achievements: str | None = None
    hackathon_participation: str | None = None
    github_url: str | None = None
    linkedin_url: str | None = None
    college_email_verified: bool | None = False
    github_verified: bool | None = False
    github_username: str | None = None
    linkedin_linked: bool | None = False
    identity_review_status: str | None = "unsubmitted"
    identity_review_notes: str | None = None
    created_at: datetime
    updated_at: datetime
