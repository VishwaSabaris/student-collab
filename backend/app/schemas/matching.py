from uuid import UUID

from pydantic import BaseModel, Field

from app.schemas.student_discovery import (
    DiscoveredLearningInterest,
    DiscoveredProject,
    DiscoveredSkill,
)


class TeammateRecommendation(BaseModel):
    user_id: UUID
    full_name: str
    college: str | None = None
    department: str | None = None
    year_of_study: int | None = None
    bio: str | None = None
    github_url: str | None = None
    linkedin_url: str | None = None
    skills: list[DiscoveredSkill] = Field(default_factory=list)
    projects: list[DiscoveredProject] = Field(default_factory=list)
    learning_interests: list[DiscoveredLearningInterest] = Field(default_factory=list)
    compatibility_score: int
    skill_compatibility: int
    domain_compatibility: int
    experience_relevance: int
    complementary_skills: list[str] = Field(default_factory=list)
    missing_skills_contributed: list[str] = Field(default_factory=list)
    recommendation_reasons: list[str] = Field(default_factory=list)
    invite_eligible: bool = True


class TeammateRecommendationListResponse(BaseModel):
    team_id: UUID | None = None
    team_missing_domains: list[str] = Field(default_factory=list)
    items: list[TeammateRecommendation]
    total: int
    limit: int
    offset: int
