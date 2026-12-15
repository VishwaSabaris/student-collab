"""Scheduled job to dispatch non-duplicate hackathon deadline reminders."""

import logging

from app.database import SessionLocal
from app.services.notification_service import dispatch_deadline_reminders

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def main() -> None:
    with SessionLocal() as db:
        count = dispatch_deadline_reminders(db, hours_ahead=48)
        logger.info("Dispatched %d hackathon deadline reminder(s).", count)


if __name__ == "__main__":
    main()
