from __future__ import annotations

import logging
from typing import Any

from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.services.hackathon_ingestion import upsert_hackathons

logger = logging.getLogger("student_collab.scrapers.db_loader")


def load_hackathons_to_db(
    records: list[dict[str, Any]],
    *,
    status: str = "draft",
    publish_existing: bool = False,
    dry_run: bool = False,
    db: Session | None = None,
) -> dict[str, int]:
    """Compatibility wrapper around the canonical ingestion service."""
    if status not in {"draft", "published", "archived"}:
        raise ValueError(
            "Invalid status. Must be draft, published, or archived."
        )

    if publish_existing and status != "published":
        raise ValueError(
            "publish_existing requires status='published'"
        )

    owns_session = db is None

    if owns_session:
        db = SessionLocal()

    try:
        return upsert_hackathons(
            db,
            records,
            dry_run=dry_run,
            status=status,
            publish_existing=publish_existing,
        )
    except Exception:
        logger.exception("Failed to load hackathons into database")
        raise
    finally:
        if owns_session:
            db.close()