"""Publish scraped draft hackathons whose registration is still open.

Run after run_scraper.py. Only touches drafts from scraped platforms
(devpost, unstop) so manually created or archived events are left alone.
"""

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from sqlalchemy import text

from app.database import engine

PUBLISH_SQL = text(
    """
    UPDATE hackathons
    SET status = 'published', updated_at = now()
    WHERE status = 'draft'
      AND platform IN ('devpost', 'unstop')
      AND (registration_deadline IS NULL OR registration_deadline > now())
    """
)


def main() -> int:
    with engine.begin() as conn:
        published = conn.execute(PUBLISH_SQL).rowcount
        total = conn.execute(
            text("SELECT count(*) FROM hackathons WHERE status = 'published'")
        ).scalar_one()
    print(f"Published {published} new hackathons. Total live: {total}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
