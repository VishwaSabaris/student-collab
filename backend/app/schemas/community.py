from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field


class CommunityPostCreate(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    content: str = Field(min_length=3, max_length=5000)
    category: Literal[
        "discussion",
        "showcase",
        "help",
        "team_search",
        "learning_update",
        "announcement",
    ] = "discussion"


class CommunityPostUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=200)
    content: str | None = Field(default=None, min_length=3, max_length=5000)
    category: (
        Literal[
            "discussion",
            "showcase",
            "help",
            "team_search",
            "learning_update",
            "announcement",
        ]
        | None
    ) = None


class CommunityPostResponse(BaseModel):
    id: UUID
    author_id: UUID
    author_name: str
    title: str
    content: str
    category: str
    is_hidden: bool
    comment_count: int
    reaction_count: int = 0
    user_reaction: str | None = None
    created_at: datetime
    updated_at: datetime


class CommunityReactionRequest(BaseModel):
    reaction_type: Literal["like", "celebrate", "insightful"] = "like"


class CommunityReportRequest(BaseModel):
    reason: str = Field(min_length=3, max_length=500)


class CommunityPostListResponse(BaseModel):
    items: list[CommunityPostResponse]
    total: int
    limit: int
    offset: int


class CommunityCommentCreate(BaseModel):
    content: str = Field(min_length=1, max_length=2000)


class CommunityCommentResponse(BaseModel):
    id: UUID
    post_id: UUID
    author_id: UUID
    author_name: str
    content: str
    is_hidden: bool
    created_at: datetime
    updated_at: datetime
