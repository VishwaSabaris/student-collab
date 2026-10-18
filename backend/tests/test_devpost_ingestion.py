from app.services.devpost_ingestion import normalize_devpost_record


def test_normalizes_valid_devpost_record():
    record = normalize_devpost_record(
        {
            "title": "AI Hackathon",
            "url": "https://devpost.com/hackathons/example",
            "description": "Build an AI application",
        }
    )

    assert record is not None
    assert record["title"] == "AI Hackathon"
    assert record["platform"] == "devpost"
    assert record["source_url"] == (
        "https://devpost.com/hackathons/example"
    )


def test_rejects_non_devpost_url():
    record = normalize_devpost_record(
        {
            "title": "Untrusted entry",
            "url": "https://example.com/hackathons/example",
        }
    )

    assert record is None


def test_rejects_missing_title():
    record = normalize_devpost_record(
        {"url": "https://devpost.com/hackathons/example"}
    )

    assert record is None