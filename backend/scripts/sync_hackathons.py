from __future__ import annotations

import argparse
import logging
import os
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.database import SessionLocal
from app.services.devpost_ingestion import collect_devpost
from app.services.hackathon_ingestion import (
    collect_unstop,
    upsert_hackathons,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Synchronize Unstop and Devpost hackathons."
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Fetch and validate records without writing to PostgreSQL.",
    )
    parser.add_argument(
        "--max-pages",
        type=int,
        default=10,
        help="Maximum Unstop result pages to fetch.",
    )
    args = parser.parse_args()

    if args.max_pages < 1:
        parser.error("--max-pages must be at least 1")

    records: list[dict] = []
    source_errors = 0

    # Source 1: Unstop
    try:
        unstop_records = collect_unstop(max_pages=args.max_pages)
        records.extend(unstop_records)
        logger.info("Unstop: collected %d records", len(unstop_records))
    except Exception:
        source_errors += 1
        logger.exception("Unstop collection failed")

    # Source 2: Devpost, only when an authorized feed is configured.
    devpost_feed_url = os.getenv("DEVPOST_FEED_URL")

    if not devpost_feed_url:
        logger.info(
            "Devpost: skipped; DEVPOST_FEED_URL is not configured. "
            "Configure an authorized JSON feed before enabling collection."
        )
    else:
        try:
            devpost_records = collect_devpost(feed_url=devpost_feed_url)
            records.extend(devpost_records)
            logger.info(
                "Devpost: collected %d records",
                len(devpost_records),
            )
        except Exception:
            source_errors += 1
            logger.exception("Devpost collection failed")

    # Store successful source results in one transaction.
    if records:
        try:
            with SessionLocal() as db:
                summary = upsert_hackathons(
                    db,
                    records,
                    dry_run=args.dry_run,
                )
            logger.info("Combined sync summary: %s", summary)
        except Exception:
            logger.exception("Database upsert failed")
            return 1
    else:
        logger.warning("No records were collected from either source.")

    # A partial source failure is visible in the exit status.
    if source_errors:
        logger.error(
            "%d source(s) failed. Review the logs before relying on this sync.",
            source_errors,
        )
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
