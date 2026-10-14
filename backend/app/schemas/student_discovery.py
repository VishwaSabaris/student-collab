from uuid import UUID

from pydantic import BaseModel, ConfigDict


class DiscoveredSkill(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    name: str
    category: str
    proficiency: str


class DiscoveredProject(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    description: str
    technologies: str
    github_url: str | None
    live_url: str | None


class DiscoveredLearningInterest(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    topic: str
    status: str


class StudentSummary(BaseModel):
    user_id: UUID
    full_name: str
    college: str | None
    department: str | None
    year_of_study: int | None
    bio: str | None
    github_url: str | None
    linkedin_url: str | None
    skills: list[DiscoveredSkill]
    projects: list[DiscoveredProject]
    learning_interests: list[DiscoveredLearningInterest]


class StudentDiscoveryResponse(BaseModel):
    items: list[StudentSummary]
    total: int
    limit: int
    offset: int
