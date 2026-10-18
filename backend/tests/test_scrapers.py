
from __future__ import annotations

from datetime import UTC

import pytest

from scrapers.devpost_scraper import DevpostScraper
from scrapers.unstop_scraper import UnstopScraper
from scrapers.utils import (
    clean_html_text,
    normalize_http_url,
    normalize_mode,
    parse_devpost_submission_dates,
    parse_iso_datetime,
    validate_source_url,
)


def test_clean_html_text():
    html_sample = "<p>Hello <b>World</b>!</p><br/><span>Next line</span>"
    result = clean_html_text(html_sample)

    assert result is not None
    assert "Hello World!" in result
    assert "Next line" in result


def test_normalize_mode():
    assert normalize_mode("Online") == "online"
    assert normalize_mode("In person") == "offline"
    assert normalize_mode("Hybrid Event") == "hybrid"
    assert normalize_mode("globe") == "online"
    assert normalize_mode("") == "unknown"


def test_parse_iso_datetime():
    dt = parse_iso_datetime("2026-10-22T17:30:00+05:30")

    assert dt is not None
    assert dt.tzinfo == UTC
    assert dt.year == 2026

    assert parse_iso_datetime("invalid") is None
    assert parse_iso_datetime(None) is None


def test_parse_devpost_submission_dates():
    start, end = parse_devpost_submission_dates("Aug 31 - Oct 23, 2026")

    assert start is not None and start.month == 8 and start.day == 31
    assert end is not None and end.month == 10 and end.day == 23

    start2, end2 = parse_devpost_submission_dates(
        "Jul 16, 2026 - Jan 15, 2027"
    )

    assert start2 is not None and start2.year == 2026
    assert end2 is not None and end2.year == 2027

    start3, end3 = parse_devpost_submission_dates("Oct 05 - 27, 2026")

    assert start3 is not None and start3.day == 5
    assert end3 is not None and end3.day == 27


def test_validate_source_url():
    valid = validate_source_url(
        "https://example.devpost.com/challenges/foo",
        "devpost.com",
    )
    assert valid is not None

    invalid = validate_source_url(
        "http://insecure.devpost.com",
        "devpost.com",
    )
    assert invalid is None

    foreign = validate_source_url(
        "https://malicious.com",
        "devpost.com",
    )
    assert foreign is None


@pytest.mark.parametrize(
    "url",
    [
        "http://devpost.com/hackathons/test",
        "https://devpost.com.evil.example/hackathons/test",
        "https://user:pass@devpost.com/hackathons/test",
        "https://devpost.com:8443/hackathons/test",
        "https://malicious.example/hackathons/test",
        "https://devpost.com./hackathons/test",
    ],
)
def test_validate_source_url_rejects_unsafe_urls(url):
    assert validate_source_url(url, "devpost.com") is None


def test_validate_source_url_accepts_standard_https_port():
    result = validate_source_url(
        "https://devpost.com:443/hackathons/test",
        "devpost.com",
    )

    assert result is not None


@pytest.mark.parametrize(
    "url",
    [
        "http://unstop.com/hackathons/test",
        "https://unstop.com.evil.example/hackathons/test",
        "https://user:pass@unstop.com/hackathons/test",
        "https://unstop.com:8443/hackathons/test",
        "//evil.example/hackathons/test",
        "javascript:alert(1)",
        "https://malicious.example/hackathons/test",
    ],
)
def test_normalize_http_url_rejects_unsafe_urls(url):
    assert normalize_http_url(url, "https://unstop.com") is None


def test_normalize_http_url_accepts_relative_https_path():
    result = normalize_http_url(
        "/hackathons/codefest",
        "https://unstop.com",
    )

    assert result == "https://unstop.com/hackathons/codefest"


def test_normalize_http_url_accepts_unstop_subdomain():
    result = normalize_http_url(
        "https://www.unstop.com/hackathons/codefest",
        "https://unstop.com",
    )

    assert result == "https://www.unstop.com/hackathons/codefest"


def test_normalize_http_url_rejects_invalid_base_url():
    result = normalize_http_url(
        "/hackathons/codefest",
        "http://unstop.com",
    )

    assert result is None


def test_devpost_scraper_parse_item():
    scraper = DevpostScraper()
    item = {
        "title": "Hackathon 2026",
        "url": "https://hack2026.devpost.com/",
        "displayed_location": {"location": "Online"},
        "submission_period_dates": "Aug 31 - Oct 23, 2026",
        "themes": [{"name": "AI"}],
        "organization_name": "Tech Corp",
    }

    parsed = scraper._parse_item(item)

    assert parsed is not None
    assert parsed["title"] == "Hackathon 2026"
    assert parsed["platform"] == "devpost"
    assert parsed["mode"] == "online"
    assert parsed["event_start"] is not None
    assert parsed["event_end"] is not None
    assert "Tech Corp" in (parsed["description"] or "")


def test_devpost_scraper_rejects_unsafe_source_url():
    scraper = DevpostScraper()

    parsed = scraper._parse_item(
        {
            "title": "Unsafe Hackathon",
            "url": "https://user:pass@devpost.com/hackathons/test",
        }
    )

    assert parsed is None


def test_unstop_scraper_parse_item():
    scraper = UnstopScraper()
    item = {
        "title": "CodeFest",
        "seo_url": "https://unstop.com/hackathons/codefest-12345",
        "region": "offline",
        "end_date": "2026-11-20T18:00:00+05:30",
        "details": "<p>Awesome competition</p>",
        "organisation": {"name": "National Tech Institute"},
    }

    parsed = scraper._parse_item(item)

    assert parsed is not None
    assert parsed["title"] == "CodeFest"
    assert parsed["platform"] == "unstop"
    assert parsed["mode"] == "offline"
    assert parsed["registration_deadline"] is not None
    assert "Awesome competition" in (parsed["description"] or "")


def test_unstop_scraper_rejects_unsafe_source_url():
    scraper = UnstopScraper()

    parsed = scraper._parse_item(
        {
            "title": "Unsafe Hackathon",
            "seo_url": "https://unstop.com.evil.example/hackathons/test",
        }
    )

    assert parsed is None


def test_devpost_http_error_is_not_silently_ignored(monkeypatch):
    import httpx

    from scrapers import devpost_scraper

    class FakeResponse:
        status_code = 500

        def raise_for_status(self):
            raise httpx.HTTPStatusError(
                "server error",
                request=httpx.Request(
                    "GET",
                    "https://devpost.com/api/hackathons",
                ),
                response=httpx.Response(500),
            )

    class FakeClient:
        def __init__(self, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def get(self, *args, **kwargs):
            return FakeResponse()

    monkeypatch.setattr(devpost_scraper.httpx, "Client", FakeClient)

    with pytest.raises(RuntimeError, match="Devpost"):
        DevpostScraper(delay_seconds=0).scrape(max_pages=1)


def test_unstop_http_error_is_not_silently_ignored(monkeypatch):
    import httpx

    from scrapers import unstop_scraper

    class FakeResponse:
        status_code = 500

        def raise_for_status(self):
            raise httpx.HTTPStatusError(
                "server error",
                request=httpx.Request(
                    "GET",
                    "https://unstop.com/api/public/opportunity/search-result",
                ),
                response=httpx.Response(500),
            )

    class FakeClient:
        def __init__(self, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def get(self, *args, **kwargs):
            return FakeResponse()

    monkeypatch.setattr(unstop_scraper.httpx, "Client", FakeClient)

    with pytest.raises(RuntimeError, match="Unstop"):
        UnstopScraper(delay_seconds=0).scrape(max_pages=1)
