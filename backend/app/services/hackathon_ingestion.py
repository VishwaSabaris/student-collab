
from __future__ import annotations

import logging
import time
from datetime import UTC, datetime
from typing import Any
from urllib.parse import urljoin, urlparse

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.hackathon import Hackathon

logger = logging.getLogger(__name__)

UNSTOP_API_URL = (
    "https://unstop.com/api/public/opportunity/search-result"
)
UNSTOP_BASE_URL = "https://unstop.com"

VALID_PLATFORMS = {"unstop", "devpost"}
VALID_STATUSES = {"draft", "published", "archived"}


def parse_datetime(value: Any) -> datetime | None:
    """Parse an ISO-style date or datetime and normalize it to UTC."""
    if not isinstance(value, str) or not value.strip():
        return None

    value = value.strip()

    if value.lower() in {"n/a", "na", "unknown", "none"}:
        return None

    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        try:
            parsed = datetime.strptime(value, "%Y-%m-%d")
        except ValueError:
            return None

    if parsed.tzinfo is None or parsed.utcoffset() is None:
        return parsed.replace(tzinfo=UTC)

    return parsed.astimezone(UTC)


def normalize_event_dates(
    event_start: Any,
    event_end: Any,
) -> tuple[datetime | None, datetime | None] | None:
    """Normalize event dates to UTC and reject invalid ranges."""
    normalized: list[datetime | None] = []

    for value in (event_start, event_end):
        if value is not None and not isinstance(value, datetime):
            return None

        if value is not None:
            if value.tzinfo is None or value.utcoffset() is None:
                value = value.replace(tzinfo=UTC)
            else:
                value = value.astimezone(UTC)

        normalized.append(value)

    start, end = normalized

    if start is not None and end is not None and end < start:
        return None

    return start, end


def normalize_url(value: Any, base_url: str) -> str | None:
    """Normalize an HTTPS URL and reject credentials or invalid hosts."""
    if not isinstance(value, str) or not value.strip():
        return None

    try:
        url = urljoin(base_url, value.strip())
        parsed = urlparse(url)

        if (
            parsed.scheme != "https"
            or not parsed.hostname
            or parsed.username is not None
            or parsed.password is not None
            or parsed.port not in (None, 443)
        ):
            return None

        return url
    except (ValueError, TypeError):
        return None


def validate_record_url(value: Any) -> str | None:
    """Validate an absolute HTTPS URL for a normalized ingestion record."""
    if not isinstance(value, str) or not value.strip():
        return None

    try:
        parsed = urlparse(value.strip())

        if (
            parsed.scheme != "https"
            or not parsed.hostname
            or parsed.username is not None
            or parsed.password is not None
            or parsed.port not in (None, 443)
        ):
            return None

        return value.strip()
    except (ValueError, TypeError):
        return None


def collect_unstop(
    *,
    max_pages: int = 10,
    per_page: int = 20,
    delay_seconds: float = 1.0,
) -> list[dict[str, Any]]:
    """Collect listing metadata from Unstop's currently used endpoint.

    Confirm that use of this endpoint is permitted before production
    scheduling. Unknown dates and descriptions are deliberately left empty.
    """
    if max_pages < 1:
        raise ValueError("max_pages must be at least 1")

    if per_page < 1:
        raise ValueError("per_page must be at least 1")

    if delay_seconds < 0:
        raise ValueError("delay_seconds cannot be negative")

    records: list[dict[str, Any]] = []

    params: dict[str, Any] = {
        "opportunity": "hackathons",
        "oppstatus": "open",
        "category": "Programming",
        "payment": "unpaid",
        "per_page": min(per_page, 50),
    }

    headers = {
        "User-Agent": "StudentCollab-HackathonDiscovery/1.0",
        "Accept": "application/json",
    }

    with httpx.Client(
        timeout=30.0,
        follow_redirects=True,
        headers=headers,
    ) as client:
        for page_number in range(1, max_pages + 1):
            params["page"] = page_number

            response = client.get(UNSTOP_API_URL, params=params)
            response.raise_for_status()
            payload = response.json()

            if not isinstance(payload, dict):
                logger.warning(
                    "Unstop returned an unexpected payload on page %d",
                    page_number,
                )
                break

            data = payload.get("data")
            items = data.get("data", []) if isinstance(data, dict) else []

            if not isinstance(items, list) or not items:
                break

            for item in items:
                if not isinstance(item, dict):
                    continue

                title = item.get("title")
                if not isinstance(title, str) or not title.strip():
                    continue

                source_url = normalize_url(
                    item.get("seo_url"),
                    UNSTOP_BASE_URL,
                )

                if not source_url:
                    continue

                deadline = parse_datetime(item.get("regn_close_date"))

                records.append(
                    {
                        "title": title.strip()[:200],
                        "description": None,
                        "platform": "unstop",
                        "source_url": source_url,
                        "application_url": source_url,
                        "registration_deadline": deadline,
                        "event_start": None,
                        "event_end": None,
                        "mode": "unknown",
                    }
                )

            if len(items) < params["per_page"]:
                break

            if delay_seconds > 0 and page_number < max_pages:
                time.sleep(delay_seconds)

    return records


def upsert_hackathons(
    db: Session,
    records: list[dict[str, Any]],
    *,
    dry_run: bool = False,
    status: str = "draft",
    publish_existing: bool = False,
) -> dict[str, int]:
    """Insert or update normalized records in one database transaction.

    New records default to draft. Existing statuses and manually assigned
    creators are preserved unless explicit publication of existing drafts
    is requested.

    Invalid records are skipped. Database failures roll back the transaction.
    """
    if status not in VALID_STATUSES:
        raise ValueError(
            "status must be draft, published, or archived"
        )

    if publish_existing and status != "published":
        raise ValueError(
            "publish_existing requires status='published'"
        )

    inserted = 0
    updated = 0
    skipped = 0
    seen_keys: set[tuple[str, str]] = set()

    try:
        for record in records:
            if not isinstance(record, dict):
                skipped += 1
                continue

            title = record.get("title")
            platform = record.get("platform")
            source_url = validate_record_url(record.get("source_url"))
            application_url = validate_record_url(
                record.get("application_url")
            )

            if (
                not isinstance(title, str)
                or not title.strip()
                or len(title.strip()) > 200
                or platform not in VALID_PLATFORMS
                or source_url is None
                or application_url is None
            ):
                skipped += 1
                continue

            dates = normalize_event_dates(
                record.get("event_start"),
                record.get("event_end"),
            )

            if dates is None:
                logger.warning(
                    "Skipping hackathon with invalid event dates: %s",
                    title.strip(),
                )
                skipped += 1
                continue
            record_key = (platform, source_url)
            if record_key in seen_keys:
                skipped += 1
                continue

            seen_keys.add(record_key)

            event_start, event_end = dates

            registration_deadline = record.get("registration_deadline")

            if registration_deadline is not None:
                if not isinstance(registration_deadline, datetime):
                    skipped += 1
                    continue

                if (
                    registration_deadline.tzinfo is None
                    or registration_deadline.utcoffset() is None
                ):
                    registration_deadline = registration_deadline.replace(
                        tzinfo=UTC
                    )
                else:
                    registration_deadline = (
                        registration_deadline.astimezone(UTC)
                    )

            existing = db.scalar(
                select(Hackathon).where(
                    Hackathon.platform == platform,
                    Hackathon.source_url == source_url,
                )
            )

            if existing is None:
                if not dry_run:
                    db.add(
                        Hackathon(
                            title=title.strip(),
                            description=record.get("description"),
                            platform=platform,
                            source_url=source_url,
                            application_url=application_url,
                            registration_deadline=registration_deadline,
                            event_start=event_start,
                            event_end=event_end,
                            mode=record.get("mode") or "unknown",
                            status=status,
                            created_by=None,
                        )
                    )

                inserted += 1
                continue

            if not dry_run:
                existing.title = title.strip()
                existing.application_url = application_url

                source_fields = {
                    "description": record.get("description"),
                    "registration_deadline": registration_deadline,
                    "event_start": event_start,
                    "event_end": event_end,
                    "mode": record.get("mode"),
                }

                for field, value in source_fields.items():
                    if value is not None:
                        if field == "mode" and value == "unknown":
                            continue

                        setattr(existing, field, value)

                if (
                    publish_existing
                    and status == "published"
                    and existing.status == "draft"
                ):
                    existing.status = "published"

            updated += 1

        if not dry_run:
            db.commit()

        summary = {
            "received": len(records),
            "inserted": inserted,
            "updated": updated,
            "skipped": skipped,
            "dry_run": int(dry_run),
        }

        logger.info("Hackathon ingestion completed: %s", summary)
        return summary

    except Exception:
        if not dry_run:
            db.rollback()

        logger.exception("Hackathon ingestion transaction failed")
        raise
