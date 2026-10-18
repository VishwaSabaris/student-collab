from __future__ import annotations

import logging
import time
from typing import Any

import httpx

from scrapers.utils import (
    clean_html_text,
    normalize_mode,
    parse_devpost_submission_dates,
    validate_source_url,
)

logger = logging.getLogger("student_collab.scrapers.devpost")

DEVPOST_API_URL = "https://devpost.com/api/hackathons"
DEFAULT_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/124.0.0.0 Safari/537.36"
)


class DevpostScraper:
    """Scraper for Devpost hackathons."""

    def __init__(
        self,
        *,
        timeout: float = 30.0,
        delay_seconds: float = 0.5,
        user_agent: str = DEFAULT_USER_AGENT,
    ) -> None:
        self.timeout = timeout
        self.delay_seconds = delay_seconds
        self.headers = {
            "User-Agent": user_agent,
            "Accept": "application/json",
            "Accept-Language": "en-US,en;q=0.9",
        }

    def _build_description(self, item: dict[str, Any]) -> str | None:
        """Construct a detailed, readable description from hackathon metadata."""
        parts: list[str] = []

        org = item.get("organization_name")
        if org and isinstance(org, str) and org.strip():
            parts.append(f"Organized by: {org.strip()}")

        themes = item.get("themes")
        if isinstance(themes, list) and themes:
            theme_names = [
                t.get("name")
                for t in themes
                if isinstance(t, dict) and t.get("name")
            ]
            if theme_names:
                parts.append(f"Themes: {', '.join(theme_names)}")

        prize = item.get("prize_amount")
        if prize and isinstance(prize, str):
            clean_prize = clean_html_text(prize)
            if clean_prize:
                parts.append(f"Prizes: {clean_prize}")

        eligibility = item.get(
            "eligibility_requirement_invite_only_description"
        )
        if eligibility and isinstance(eligibility, str):
            clean_elig = clean_html_text(eligibility)
            if clean_elig:
                parts.append(f"Eligibility: {clean_elig}")

        time_left = item.get("time_left_to_submission")
        if time_left and isinstance(time_left, str):
            parts.append(f"Time left to submit: {time_left.strip()}")

        dates_str = item.get("submission_period_dates")
        if dates_str and isinstance(dates_str, str):
            parts.append(f"Submission period: {dates_str.strip()}")

        if not parts:
            return None

        return "\n\n".join(parts)

    def _parse_item(self, item: dict[str, Any]) -> dict[str, Any] | None:
        """Transform a raw Devpost API hackathon item into the standardized dict."""
        title = item.get("title")
        if not title or not isinstance(title, str) or not title.strip():
            return None

        url = item.get("url") or item.get("submission_gallery_url")
        source_url = validate_source_url(url, "devpost.com")
        if not source_url:
            return None

        apply_url = (
            item.get("start_a_submission_url")
            or item.get("url")
            or source_url
        )
        application_url = validate_source_url(apply_url, "devpost.com") or source_url

        # Parse mode from displayed location
        displayed_loc = item.get("displayed_location") or {}
        loc_str = ""
        if isinstance(displayed_loc, dict):
            loc_str = displayed_loc.get("location") or displayed_loc.get("icon") or ""
        elif isinstance(displayed_loc, str):
            loc_str = displayed_loc

        mode = normalize_mode(loc_str)

        # Parse dates
        dates_str = item.get("submission_period_dates")
        start_date, end_date = parse_devpost_submission_dates(dates_str)

        # Registration deadline defaults to submission end date
        registration_deadline = end_date

        description = self._build_description(item)

        return {
            "title": title.strip()[:200],
            "description": description,
            "platform": "devpost",
            "source_url": source_url,
            "application_url": application_url,
            "registration_deadline": registration_deadline,
            "event_start": start_date,
            "event_end": end_date,
            "mode": mode,
        }

    def scrape(
        self,
        *,
        max_pages: int = 5,
        statuses: list[str] | None = None,
    ) -> list[dict[str, Any]]:
        """Scrape Devpost hackathons across pages and status filters.

        Args:
            max_pages: Maximum number of pages to fetch per status.
            statuses: List of status strings, defaults to ['open', 'upcoming'].

        Returns:
            List of normalized hackathon dictionaries.
        """
        if statuses is None:
            statuses = ["open", "upcoming"]

        collected: list[dict[str, Any]] = []
        seen_urls: set[str] = set()

        with httpx.Client(
            timeout=self.timeout,
            headers=self.headers,
            follow_redirects=True,
        ) as client:
            for status in statuses:
                logger.info(
                    "Devpost: scraping status '%s' (max %d pages)...",
                    status,
                    max_pages,
                )
                for page in range(1, max_pages + 1):
                    params = {
                        "status[]": status,
                        "page": page,
                    }

                    try:
                        response = client.get(DEVPOST_API_URL, params=params)
                        if response.status_code == 404:
                            break
                        response.raise_for_status()
                        payload = response.json()
                    except (httpx.HTTPError, ValueError) as err:
                        message = (
                            f"Devpost request failed on page {page} "
                            f"for status {status!r}: {err}"
                        )
                        logger.exception(message)
                        raise RuntimeError(message) from err

                    hackathons = payload.get("hackathons", [])
                    if not hackathons or not isinstance(hackathons, list):
                        break

                    page_count = 0
                    for raw_item in hackathons:
                        if not isinstance(raw_item, dict):
                            continue

                        record = self._parse_item(raw_item)
                        if record is None:
                            continue

                        if record["source_url"] in seen_urls:
                            continue

                        seen_urls.add(record["source_url"])
                        collected.append(record)
                        page_count += 1

                    logger.info(
                        "Devpost [%s]: page %d returned %d new hackathons (total: %d)",
                        status,
                        page,
                        page_count,
                        len(collected),
                    )

                    if len(hackathons) < 9:
                        # Devpost default page size is 9, less means last page
                        break

                    if self.delay_seconds > 0:
                        time.sleep(self.delay_seconds)

        logger.info("Devpost: total scraped hackathons = %d", len(collected))
        return collected
