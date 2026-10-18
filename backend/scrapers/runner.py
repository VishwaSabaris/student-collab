from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path
from typing import Any

# Ensure backend root is on sys.path
BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from scrapers.db_loader import load_hackathons_to_db
from scrapers.devpost_scraper import DevpostScraper
from scrapers.unstop_scraper import UnstopScraper

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("student_collab.scrapers.runner")


def run_scrapers(
    *,
    sources: str = "all",
    devpost_pages: int = 5,
    unstop_pages: int = 5,
    unstop_per_page: int = 20,
    status: str = "draft",
    dry_run: bool = False,
    delay: float = 0.5,
) -> dict[str, Any]:
    """Execute Devpost and/or Unstop scrapers and load into database.

    Returns:
        Dictionary containing scraping counts and database upsert summary.
    """
    records: list[dict[str, Any]] = []
    devpost_count = 0
    unstop_count = 0
    source_errors = 0

    sources = sources.strip().lower()

    # 1. Devpost
    if sources in {"all", "devpost"}:
        logger.info("Starting Devpost scraper (pages=%d)...", devpost_pages)
        try:
            devpost_scraper = DevpostScraper(delay_seconds=delay)
            devpost_records = devpost_scraper.scrape(max_pages=devpost_pages)
            devpost_count = len(devpost_records)
            records.extend(devpost_records)
            logger.info("Successfully scraped %d Devpost hackathons.", devpost_count)
        except Exception:
            source_errors += 1
            logger.exception("Devpost scraping encountered an error")

    # 2. Unstop
    if sources in {"all", "unstop"}:
        logger.info(
            "Starting Unstop scraper (pages=%d, per_page=%d)...",
            unstop_pages,
            unstop_per_page,
        )
        try:
            unstop_scraper = UnstopScraper(delay_seconds=delay)
            unstop_records = unstop_scraper.scrape(
                max_pages=unstop_pages,
                per_page=unstop_per_page,
            )
            unstop_count = len(unstop_records)
            records.extend(unstop_records)
            logger.info("Successfully scraped %d Unstop hackathons.", unstop_count)
        except Exception:
            source_errors += 1
            logger.exception("Unstop scraping encountered an error")

    logger.info("Total records scraped from all sources: %d", len(records))

    # 3. Load into Database
    db_summary: dict[str, int] = {
        "received": len(records),
        "inserted": 0,
        "updated": 0,
        "skipped": 0,
        "dry_run": int(dry_run),
    }

    if records:
        logger.info(
            "Loading records into database (status='%s', dry_run=%s)...",
            status,
            dry_run,
        )
        try:
            db_summary = load_hackathons_to_db(
                records,
                status=status,
                publish_existing=False,
                dry_run=dry_run,
            )
            logger.info("Database ingestion summary: %s", db_summary)
        except Exception:
            logger.exception("Database ingestion failed")
            raise
    else:
        logger.warning("No records to load into database.")

    return {
        "devpost_count": devpost_count,
        "unstop_count": unstop_count,
        "total_scraped": len(records),
        "source_errors": source_errors,
        "db_summary": db_summary,
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Scrape hackathons from Devpost & Unstop and insert into Student Collab database."
    )
    parser.add_argument(
        "--sources",
        choices=["all", "devpost", "unstop"],
        default="all",
        help="Which platforms to scrape (default: all)",
    )
    parser.add_argument(
        "--devpost-pages",
        type=int,
        default=5,
        help="Number of Devpost pages to fetch per status (default: 5)",
    )
    parser.add_argument(
        "--unstop-pages",
        type=int,
        default=5,
        help="Number of Unstop pages to fetch (default: 5)",
    )
    parser.add_argument(
        "--unstop-per-page",
        type=int,
        default=20,
        help="Number of items per Unstop page (default: 20)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Fetch and normalize without saving to the database",
    )
    parser.add_argument(
        "--delay",
        type=float,
        default=0.5,
        help="Politeness delay between page requests in seconds (default: 0.5)",
    )

    args = parser.parse_args()

    try:
        result = run_scrapers(
            sources=args.sources,
            devpost_pages=args.devpost_pages,
            unstop_pages=args.unstop_pages,
            unstop_per_page=args.unstop_per_page,
            dry_run=args.dry_run,
            delay=args.delay,
        )
        print("\n" + "=" * 50)
        print("🎉 SCRAPING AND INGESTION SUMMARY")
        print("=" * 50)
        print(f"Devpost Hackathons Scraped: {result['devpost_count']}")
        print(f"Unstop Hackathons Scraped:  {result['unstop_count']}")
        print(f"Total Unique Scraped:       {result['total_scraped']}")
        print("-" * 50)
        db_s = result["db_summary"]
        print(f"Database Inserted:          {db_s['inserted']}")
        print(f"Database Updated:           {db_s['updated']}")
        print(f"Database Skipped:           {db_s['skipped']}")
        print(f"Dry Run:                    {bool(db_s['dry_run'])}")
        print(f"Source Errors:              {result['source_errors']}")
        print("=" * 50 + "\n")
        return 1 if result["source_errors"] else 0
    except Exception:
        logger.exception("Scraper run failed")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
