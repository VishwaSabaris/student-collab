from __future__ import annotations

import logging
import os
from typing import Any
from urllib.parse import urlparse

import httpx

logger = logging.getLogger(__name__)

DEFAULT_TIMEOUT = 20.0


def _valid_devpost_url(value: Any) -> str | None:
    """Accept only HTTPS URLs on Devpost's domain or its subdomains."""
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


def normalize_devpost_record(item: dict[str, Any]) -> dict[str, Any] | None:
    """Normalize one record from an authorized JSON feed."""
    title = item.get("title") or item.get("name")
    if not isinstance(title, str) or not title.strip():
        return None

    source_url = _valid_devpost_url(
        item.get("url") or item.get("source_url")
    )
    if not source_url:
        return None

    application_url = _valid_devpost_url(
        item.get("application_url") or source_url
    )
    if not application_url:
        return None

    return {
        "title": title.strip()[:200],
        "description": (
            item.get("description")
            if isinstance(item.get("description"), str)
            else None
        ),
        "platform": "devpost",
        "source_url": source_url,
        "application_url": application_url,
        "registration_deadline": None,
        "event_start": None,
        "event_end": None,
        "mode": "unknown",
    }


def collect_devpost(
    *,
    feed_url: str | None = None,
) -> list[dict[str, Any]]:
    """Fetch records from an authorized Devpost data feed.

    Set DEVPOST_FEED_URL only to a feed you are authorized to use.
    This function does not scrape Devpost HTML pages.
    """
    url = feed_url or os.getenv("DEVPOST_FEED_URL")
    if not url:
        raise RuntimeError(
            "DEVPOST_FEED_URL is not configured. "
            "Configure an authorized Devpost API or feed first."
        )

    parsed = urlparse(url)
    if parsed.scheme != "https" or not parsed.hostname:
        raise ValueError("The feed URL must use HTTPS.")

    with httpx.Client(
        timeout=DEFAULT_TIMEOUT,
        follow_redirects=False,
        headers={"Accept": "application/json"},
    ) as client:
        response = client.get(url)
        response.raise_for_status()
        payload = response.json()

    if isinstance(payload, list):
        items = payload
    elif isinstance(payload, dict) and isinstance(payload.get("data"), list):
        items = payload["data"]
    elif isinstance(payload, dict) and isinstance(payload.get("results"), list):
        items = payload["results"]
    else:
        raise TypeError(
            "Unsupported feed format: expected a JSON list, "
            "'data' list, or 'results' list."
        )

    records: list[dict[str, Any]] = []
    seen_urls: set[str] = set()

    for item in items:
        if not isinstance(item, dict):
            continue

        record = normalize_devpost_record(item)
        if record is None:
            continue

        if record["source_url"] in seen_urls:
            continue

        seen_urls.add(record["source_url"])
        records.append(record)

    logger.info("Normalized %d Devpost feed records", len(records))
    return records
