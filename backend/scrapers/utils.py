from __future__ import annotations

import html
import logging
import re
from datetime import UTC, datetime
from typing import Any
from urllib.parse import urljoin, urlparse

logger = logging.getLogger(__name__)


def clean_html_text(raw_html: str | None) -> str | None:
    """Strip HTML tags, scripts, and styling, and return clean readable text."""
    if not raw_html or not isinstance(raw_html, str):
        return None

    # Strip script and style blocks
    cleaned = re.sub(
        r"<(script|style).*?</\1>",
        "",
        raw_html,
        flags=re.DOTALL | re.IGNORECASE,
    )
    # Convert breaks and paragraphs to line breaks
    cleaned = re.sub(
        r"<br\s*/?>|</p>|</div>|</li>", "\n", cleaned, flags=re.IGNORECASE
    )
    # Strip remaining HTML tags
    cleaned = re.sub(r"<[^>]+>", "", cleaned)
    # Unescape HTML entities (e.g. &amp;, &mdash;)
    cleaned = html.unescape(cleaned)
    # Normalize excessive newlines and whitespace
    cleaned = re.sub(r"[ \t]+", " ", cleaned)
    cleaned = re.sub(r"\n\s*\n+", "\n\n", cleaned).strip()

    return cleaned or None


def normalize_mode(raw_mode: Any) -> str:
    """Normalize mode string into one of 'online', 'offline', 'hybrid', 'unknown'."""
    if not raw_mode or not isinstance(raw_mode, str):
        return "unknown"

    val = raw_mode.strip().lower()
    if "hybrid" in val:
        return "hybrid"
    if "online" in val or "virtual" in val or "remote" in val or "globe" in val:
        return "online"
    if "offline" in val or "in person" in val or "in-person" in val or "on-site" in val:
        return "offline"

    # Default to offline if location looks like a physical city/venue
    if len(val) > 2 and any(char.isalpha() for char in val):
        return "offline"

    return "unknown"


def parse_iso_datetime(value: Any) -> datetime | None:
    """Parse an ISO-8601 formatted date or datetime into a UTC datetime."""
    if not value or not isinstance(value, str):
        return None

    val = value.strip()
    if not val or val.lower() in {"n/a", "na", "unknown", "none"}:
        return None

    try:
        dt = datetime.fromisoformat(val)
    except ValueError:
        try:
            dt = datetime.strptime(val, "%Y-%m-%d")
        except ValueError:
            return None

    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)
    else:
        dt = dt.astimezone(UTC)

    return dt


def parse_devpost_submission_dates(
    date_str: str | None,
) -> tuple[datetime | None, datetime | None]:
    """Parse Devpost date range strings into start and deadline/end UTC datetimes.

    Observed formats:
      - 'Jul 16, 2026 - Jan 15, 2027'
      - 'Aug 31 - Oct 23, 2026'
      - 'Oct 05 - 27, 2026'
      - 'Oct 23, 2026'
    """
    if not date_str or not isinstance(date_str, str):
        return None, None

    s = date_str.strip()

    # Case 1: 'Jul 16, 2026 - Jan 15, 2027' (different years)
    m1 = re.match(
        r"^([A-Za-z]{3}\s+\d{1,2}),?\s+(\d{4})\s*-\s*([A-Za-z]{3}\s+\d{1,2}),?\s+(\d{4})$",
        s,
    )
    if m1:
        try:
            start = datetime.strptime(
                f"{m1.group(1)} {m1.group(2)}", "%b %d %Y"
            ).replace(tzinfo=UTC)
            end = datetime.strptime(
                f"{m1.group(3)} {m1.group(4)}", "%b %d %Y"
            ).replace(tzinfo=UTC, hour=23, minute=59, second=59)
            return start, end
        except ValueError:
            pass

    # Case 2: 'Aug 31 - Oct 23, 2026' (different months, same year)
    m2 = re.match(
        r"^([A-Za-z]{3}\s+\d{1,2})\s*-\s*([A-Za-z]{3}\s+\d{1,2}),?\s+(\d{4})$",
        s,
    )
    if m2:
        try:
            start = datetime.strptime(
                f"{m2.group(1)} {m2.group(3)}", "%b %d %Y"
            ).replace(tzinfo=UTC)
            end = datetime.strptime(
                f"{m2.group(2)} {m2.group(3)}", "%b %d %Y"
            ).replace(tzinfo=UTC, hour=23, minute=59, second=59)
            return start, end
        except ValueError:
            pass

    # Case 3: 'Oct 05 - 27, 2026' (same month, same year)
    m3 = re.match(
        r"^([A-Za-z]{3})\s+(\d{1,2})\s*-\s*(\d{1,2}),?\s+(\d{4})$",
        s,
    )
    if m3:
        try:
            month = m3.group(1)
            year = m3.group(4)
            start = datetime.strptime(
                f"{month} {m3.group(2)} {year}", "%b %d %Y"
            ).replace(tzinfo=UTC)
            end = datetime.strptime(
                f"{month} {m3.group(3)} {year}", "%b %d %Y"
            ).replace(tzinfo=UTC, hour=23, minute=59, second=59)
            return start, end
        except ValueError:
            pass

    # Case 4: single date 'Oct 23, 2026'
    m4 = re.match(
        r"^([A-Za-z]{3}\s+\d{1,2}),?\s+(\d{4})$",
        s,
    )
    if m4:
        try:
            deadline = datetime.strptime(
                f"{m4.group(1)} {m4.group(2)}", "%b %d %Y"
            ).replace(tzinfo=UTC, hour=23, minute=59, second=59)
            return None, deadline
        except ValueError:
            pass

    return None, None




def validate_source_url(url: Any, allowed_domain: str) -> str | None:
    """Validate an HTTPS URL for the expected domain and safe authority."""
    if not isinstance(url, str) or not url.strip():
        return None

    cleaned = url.strip()

    try:
        parsed = urlparse(cleaned)
        hostname = parsed.hostname
        port = parsed.port
    except ValueError:
        return None

    if parsed.scheme.lower() != "https" or not hostname:
        return None

    if parsed.username is not None or parsed.password is not None:
        return None
    if port not in (None, 443):
        return None
    if hostname.endswith("."):
        return None

    hostname = hostname.lower()
    allowed = allowed_domain.lower().rstrip(".")

    if hostname != allowed and not hostname.endswith(f".{allowed}"):
        return None

    return cleaned

def normalize_http_url(value: Any, base_url: str) -> str | None:
    """Normalize a URL only when it remains on the HTTPS base domain."""
    if not isinstance(value, str) or not value.strip():
        return None

    try:
        base = urlparse(base_url)
        if (
            base.scheme.lower() != "https"
            or not base.hostname
            or base.username is not None
            or base.password is not None
            or base.port not in (None, 443)
        ):
            return None

        url = urljoin(base_url, value.strip())
        parsed = urlparse(url)
        hostname = parsed.hostname
        port = parsed.port
    except ValueError:
        return None

    if parsed.scheme.lower() != "https" or not hostname:
        return None
    if parsed.username is not None or parsed.password is not None:
        return None
    if port not in (None, 443):
        return None

    hostname = hostname.lower().rstrip(".")
    allowed = base.hostname.lower().rstrip(".")

    if hostname != allowed and not hostname.endswith(f".{allowed}"):
        return None

    return url
