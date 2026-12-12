
from __future__ import annotations

import argparse
import logging
import os
import sys
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import httpx

# Support: python devpost.py
BACKEND_DIR = Path(__file__).resolve().parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.database import SessionLocal
from app.services.hackathon_ingestion import upsert_hackathons

logger = logging.getLogger("student_collab.devpost")
TIMEOUT_SECONDS = 30.0


def validate_feed_url(url: str) -> None:
    """Require HTTPS for the configured authorized JSON feed."""
    parsed = urlparse(url)

    if parsed.scheme != "https" or not parsed.hostname:
        raise ValueError("DEVPOST_FEED_URL must be an HTTPS URL.")


def valid_devpost_url(value: Any) -> str | None:
    """Validate a Devpost hackathon URL."""
    if not isinstance(value, str) or not value.strip():
        return None

    url = value.strip()
    parsed = urlparse(url)

    if parsed.scheme != "https" or not parsed.hostname:
        return None

    hostname = parsed.hostname.lower()
    if hostname != "devpost.com" and not hostname.endswith(".devpost.com"):
        return None

    return url


def normalize_record(item: dict[str, Any]) -> dict[str, Any] | None:
    """Convert one authorized feed record to the Student Collab schema."""
    title = item.get("title") or item.get("name")
    if not isinstance(title, str) or not title.strip():
        return None

    source_url = valid_devpost_url(
        item.get("url") or item.get("source_url")
    )
    if not source_url:
        return None

    application_url = valid_devpost_url(
        item.get("application_url") or source_url
    )
    if not application_url:
        return None

    deadline = item.get("registration_deadline") or item.get("deadline")
    if not isinstance(deadline, str):
        deadline = None

    description = item.get("description")
    if not isinstance(description, str):
        description = None

    return {
        "title": title.strip()[:200],
        "description": description,
        "platform": "devpost",
        "source_url": source_url,
        "application_url": application_url,
        "registration_deadline": deadline,
        "event_start": None,
        "event_end": None,
        "mode": "unknown",
    }


def collect_devpost(
    feed_url: str,
) -> list[dict[str, Any]]:
    """Fetch records from an authorized Devpost JSON feed."""
    validate_feed_url(feed_url)

    with httpx.Client(
        timeout=TIMEOUT_SECONDS,
        follow_redirects=False,
        headers={"Accept": "application/json"},
    ) as client:
        response = client.get(feed_url)
        response.raise_for_status()
        payload = response.json()

    if isinstance(payload, list):
        items = payload
    elif isinstance(payload, dict) and isinstance(payload.get("data"), list):
        items = payload["data"]
    elif isinstance(payload, dict) and isinstance(
        payload.get("results"), list
    ):
        items = payload["results"]
    else:
        raise TypeError(
            "Expected a JSON list, a 'data' list, or a 'results' list."
        )

    records: list[dict[str, Any]] = []
    seen_urls: set[str] = set()

    for item in items:
        if not isinstance(item, dict):
            continue

        record = normalize_record(item)
        if record is None:
            continue

        if record["source_url"] in seen_urls:
            continue

        seen_urls.add(record["source_url"])
        records.append(record)

    return records


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Import Devpost records into Student Collab."
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Fetch records without modifying PostgreSQL.",
    )
    args = parser.parse_args()

    feed_url = os.getenv("DEVPOST_FEED_URL")
    if not feed_url:
        logger.error(
            "DEVPOST_FEED_URL is not configured. "
            "Set it to an authorized Devpost JSON feed."
        )
        return 1

    try:
        records = collect_devpost(feed_url)
        logger.info("Collected %d Devpost records", len(records))

        if not records:
            logger.warning("No valid Devpost records were found.")
            return 0

        with SessionLocal() as db:
            summary = upsert_hackathons(
                db,
                records,
                dry_run=args.dry_run,
            )

        logger.info("Devpost sync summary: %s", summary)
        return 0

    except Exception:
        logger.exception("Devpost ingestion failed")
        return 1


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    raise SystemExit(main())
