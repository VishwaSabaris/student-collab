from datetime import UTC, datetime
from unittest.mock import MagicMock
from uuid import uuid4

import pytest

from scrapers.db_loader import load_hackathons_to_db


@pytest.fixture
def valid_record():
    return {
        "title": "AI Hackathon",
        "platform": "devpost",
        "source_url": "https://example.devpost.com/hackathons/ai",
        "application_url": "https://example.devpost.com/hackathons/ai",
        "description": "Test event",
        "event_start": datetime(2026, 11, 1, tzinfo=UTC),
        "event_end": datetime(2026, 11, 2, tzinfo=UTC),
        "mode": "online",
    }


@pytest.fixture
def existing_hackathon(valid_record):
    existing = MagicMock()
    existing.id = uuid4()
    existing.title = valid_record["title"]
    existing.platform = valid_record["platform"]
    existing.source_url = valid_record["source_url"]
    existing.application_url = valid_record["application_url"]
    existing.description = valid_record["description"]
    existing.registration_deadline = None
    existing.event_start = valid_record["event_start"]
    existing.event_end = valid_record["event_end"]
    existing.mode = "online"
    existing.status = "draft"
    existing.created_by = uuid4()
    return existing


def test_dry_run_does_not_write_or_commit(valid_record):
    db = MagicMock()
    db.scalar.return_value = None

    result = load_hackathons_to_db(
        [valid_record],
        dry_run=True,
        db=db,
    )

    assert result == {
        "received": 1,
        "inserted": 1,
        "updated": 0,
        "skipped": 0,
        "dry_run": 1,
    }
    db.add.assert_not_called()
    db.commit.assert_not_called()
    db.rollback.assert_not_called()


def test_invalid_date_range_is_skipped(valid_record):
    db = MagicMock()
    db.scalar.return_value = None
    valid_record["event_end"] = datetime(2026, 10, 31, tzinfo=UTC)

    result = load_hackathons_to_db([valid_record], db=db)

    assert result["inserted"] == 0
    assert result["updated"] == 0
    assert result["skipped"] == 1
    db.scalar.assert_not_called()
    db.add.assert_not_called()
    db.commit.assert_called_once()


def test_existing_draft_is_not_published(
    valid_record,
    existing_hackathon,
):
    db = MagicMock()
    db.scalar.return_value = existing_hackathon

    result = load_hackathons_to_db(
        [valid_record],
        status="published",
        publish_existing=False,
        db=db,
    )

    assert result["updated"] == 1
    assert existing_hackathon.status == "draft"
    db.commit.assert_called_once()


def test_existing_draft_can_be_explicitly_published(
    valid_record,
    existing_hackathon,
):
    db = MagicMock()
    db.scalar.return_value = existing_hackathon

    result = load_hackathons_to_db(
        [valid_record],
        status="published",
        publish_existing=True,
        db=db,
    )

    assert result["updated"] == 1
    assert existing_hackathon.status == "published"
    db.commit.assert_called_once()


@pytest.mark.parametrize("existing_status", ["published", "archived"])
def test_existing_non_draft_status_is_preserved(
    valid_record,
    existing_hackathon,
    existing_status,
):
    existing_hackathon.status = existing_status
    db = MagicMock()
    db.scalar.return_value = existing_hackathon

    load_hackathons_to_db(
        [valid_record],
        status="published",
        publish_existing=True,
        db=db,
    )

    assert existing_hackathon.status == existing_status


def test_existing_creator_is_preserved(
    valid_record,
    existing_hackathon,
):
    creator_id = existing_hackathon.created_by
    db = MagicMock()
    db.scalar.return_value = existing_hackathon

    load_hackathons_to_db([valid_record], db=db)

    assert existing_hackathon.created_by == creator_id


def test_existing_record_is_updated_without_adding_another(
    valid_record,
    existing_hackathon,
):
    db = MagicMock()
    db.scalar.return_value = existing_hackathon

    result = load_hackathons_to_db([valid_record], db=db)

    assert result["inserted"] == 0
    assert result["updated"] == 1
    db.add.assert_not_called()
    db.commit.assert_called_once()


def test_database_failure_rolls_back_and_reraises(valid_record):
    db = MagicMock()
    db.scalar.return_value = None
    db.commit.side_effect = RuntimeError("simulated database failure")

    with pytest.raises(
        RuntimeError,
        match="simulated database failure",
    ):
        load_hackathons_to_db([valid_record], db=db)

    db.add.assert_called_once()
    db.commit.assert_called_once()
    db.rollback.assert_called_once()


def test_query_failure_rolls_back_and_reraises(valid_record):
    db = MagicMock()
    db.scalar.side_effect = RuntimeError("simulated query failure")

    with pytest.raises(
        RuntimeError,
        match="simulated query failure",
    ):
        load_hackathons_to_db([valid_record], db=db)

    db.rollback.assert_called_once()
    db.commit.assert_not_called()


@pytest.mark.parametrize(
    ("status", "publish_existing"),
    [
        ("invalid", False),
        ("draft", True),
        ("archived", True),
    ],
)
def test_invalid_status_options_are_rejected(
    valid_record,
    status,
    publish_existing,
):
    db = MagicMock()

    with pytest.raises(ValueError):
        load_hackathons_to_db(
            [valid_record],
            status=status,
            publish_existing=publish_existing,
            db=db,
        )

    db.scalar.assert_not_called()
    db.commit.assert_not_called()
    db.rollback.assert_not_called()


def test_duplicate_records_in_same_batch_are_not_inserted_twice(
    valid_record,
):
    db = MagicMock()
    db.scalar.return_value = None

    duplicate = valid_record.copy()

    result = load_hackathons_to_db(
        [valid_record, duplicate],
        db=db,
    )

    assert result["received"] == 2
    assert result["inserted"] == 1
    assert result["skipped"] == 1
    assert db.add.call_count == 1
    db.commit.assert_called_once()
