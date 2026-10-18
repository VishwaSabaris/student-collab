from __future__ import annotations

import logging
import time
from typing import Any

import httpx

from scrapers.utils import (
    clean_html_text,
    normalize_http_url,
    normalize_mode,
    parse_iso_datetime,
)

logger = logging.getLogger("student_collab.scrapers.unstop")

UNSTOP_API_URL = "https://unstop.com/api/public/opportunity/search-result"
UNSTOP_BASE_URL = "https://unstop.com"
DEFAULT_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/124.0.0.0 Safari/537.36"
)


class UnstopScraper:
    """Scraper for Unstop hackathons."""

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
        """Extract and clean detailed description, organization, and eligibility info."""
        parts: list[str] = []

        org = item.get("organisation")
        if isinstance(org, dict):
            org_name = org.get("name")
            if org_name:
                parts.append(f"Organized by: {org_name}")
        elif isinstance(org, str) and org.strip():
            parts.append(f"Organized by: {org.strip()}")

        raw_details = item.get("details")
        clean_details = clean_html_text(raw_details)
        if clean_details:
            # Keep first 3000 chars of details to avoid overwhelming database
            parts.append(clean_details[:3000].strip())

        filters = item.get("filters")
        if isinstance(filters, list) and filters:
            elig_list = [
                f.get("name")
                for f in filters
                if isinstance(f, dict) and f.get("name")
            ]
            if elig_list:
                parts.append(f"Eligibility: {', '.join(elig_list)}")

        prizes = item.get("prizes")
        if prizes and isinstance(prizes, str):
            clean_prizes = clean_html_text(prizes)
            if clean_prizes:
                parts.append(f"Prizes: {clean_prizes}")

        if not parts:
            return None

        return "\n\n".join(parts)

    def _parse_item(self, item: dict[str, Any]) -> dict[str, Any] | None:
        """Transform a raw Unstop opportunity item into a standardized hackathon record."""
        title = item.get("title")
        if not title or not isinstance(title, str) or not title.strip():
            return None

        raw_url = item.get("seo_url") or item.get("public_url")
        source_url = normalize_http_url(raw_url, UNSTOP_BASE_URL)
        if not source_url:
            return None

        # Mode detection from region
        raw_region = item.get("region")
        mode = normalize_mode(raw_region)

        # Dates: registration close date or end date
        regn_close = parse_iso_datetime(item.get("regn_close_date"))
        end_date = parse_iso_datetime(item.get("end_date"))
        start_date = parse_iso_datetime(item.get("start_date"))

        registration_deadline = regn_close or end_date

        description = self._build_description(item)

        return {
            "title": title.strip()[:200],
            "description": description,
            "platform": "unstop",
            "source_url": source_url,
            "application_url": source_url,
            "registration_deadline": registration_deadline,
            "event_start": start_date,
            "event_end": end_date,
            "mode": mode,
        }

    def scrape(
        self,
        *,
        max_pages: int = 5,
        per_page: int = 20,
    ) -> list[dict[str, Any]]:
        """Scrape Unstop hackathon opportunities page by page.

        Args:
            max_pages: Number of pages to fetch.
            per_page: Number of items per page (default 20, max 50).

        Returns:
            List of normalized hackathon dictionaries.
        """
        collected: list[dict[str, Any]] = []
        seen_urls: set[str] = set()

        params: dict[str, Any] = {
            "opportunity": "hackathons",
            "oppstatus": "open",
            "per_page": min(max(per_page, 1), 50),
        }

        with httpx.Client(
            timeout=self.timeout,
            headers=self.headers,
            follow_redirects=True,
        ) as client:
            logger.info(
                "Unstop: scraping up to %d pages (per_page=%d)...",
                max_pages,
                params["per_page"],
            )

            for page in range(1, max_pages + 1):
                params["page"] = page

                try:
                    response = client.get(UNSTOP_API_URL, params=params)
                    if response.status_code == 404:
                        break
                    response.raise_for_status()
                    payload = response.json()
                except (httpx.HTTPError, ValueError) as err:
                    message = f"Unstop request failed on page {page}: {err}"
                    logger.exception(message)
                    raise RuntimeError(message) from err

                items = payload.get("data", {}).get("data", [])
                if not items or not isinstance(items, list):
                    break

                page_count = 0
                for raw_item in items:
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
                    "Unstop: page %d returned %d new hackathons (total: %d)",
                    page,
                    page_count,
                    len(collected),
                )

                if len(items) < params["per_page"]:
                    break

                if self.delay_seconds > 0:
                    time.sleep(self.delay_seconds)

        logger.info("Unstop: total scraped hackathons = %d", len(collected))
        return collected
