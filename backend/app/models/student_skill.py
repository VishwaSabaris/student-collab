import uuid
from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
    Uuid,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class StudentSkill(Base):
    __tablename__ = "student_skills"
    __table_args__ = (
        CheckConstraint(
            "category IN ('technical', 'non_technical')",
            name="ck_student_skills_category",
        ),
        CheckConstraint(
            "proficiency IN ('beginner', 'intermediate', 'advanced')",
            name="ck_student_skills_proficiency",
        ),
        Index(
            "uq_student_skills_user_name_lower",
            "user_id",
            text("lower(name)"),
            unique=True,
        ),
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
        index=True,
    )
    name: Mapped[str] = mapped_column(
        String(80),
        nullable=False,
    )
    category: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )
    proficiency: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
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
