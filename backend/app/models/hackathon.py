import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Hackathon(Base):
    __tablename__ = "hackathons"
    __table_args__ = (
        CheckConstraint(
            "platform IN ('devpost', 'unstop', 'other', 'manual')",
            name="ck_hackathons_platform",
        ),
        CheckConstraint(
            "mode IN ('online', 'offline', 'hybrid', 'unknown')",
            name="ck_hackathons_mode",
        ),
        CheckConstraint(
            "status IN ('draft', 'published', 'archived')",
            name="ck_hackathons_status",
        ),
        UniqueConstraint(
            "platform",
            "source_url",
            name="uq_hackathons_platform_source_url",
        ),
        Index("ix_hackathons_status", "status"),
        Index("ix_hackathons_registration_deadline", "registration_deadline"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    platform: Mapped[str] = mapped_column(
        String(20),
        default="manual",
        nullable=False,
    )
    source_url: Mapped[str | None] = mapped_column(String(1000))
    application_url: Mapped[str] = mapped_column(String(1000), nullable=False)
    registration_deadline: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True)
    )
    event_start: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    event_end: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    mode: Mapped[str] = mapped_column(
        String(20),
        default="unknown",
        nullable=False,
    )
    domain: Mapped[str | None] = mapped_column(String(80))
    category: Mapped[str | None] = mapped_column(String(80))
    eligibility: Mapped[str | None] = mapped_column(String(120))
    is_free: Mapped[bool | None] = mapped_column(Boolean)
    status: Mapped[str] = mapped_column(
        String(20),
        default="draft",
        nullable=False,
    )
    created_by: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )


class SavedHackathon(Base):
    __tablename__ = "saved_hackathons"
    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "hackathon_id",
            name="uq_saved_hackathons_user_hackathon",
        ),
        Index("ix_saved_hackathons_user_id", "user_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    hackathon_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("hackathons.id", ondelete="CASCADE"),
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
