from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.dependencies import get_db
from app.main import app
from app.models.hackathon import Hackathon

NOW = datetime.now(UTC)


@pytest.fixture
def client():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Hackathon.__table__.create(bind=engine)

    testing_session_local = sessionmaker(
        bind=engine,
        autoflush=False,
        autocommit=False,
    )

    def override_db():
        with testing_session_local() as db:
            yield db

    app.dependency_overrides[get_db] = override_db

    with TestClient(app) as test_client:
        yield test_client, testing_session_local

    app.dependency_overrides.clear()
    Hackathon.__table__.drop(bind=engine)
    engine.dispose()


def make_hackathon(
    title="Student AI Hackathon",
    *,
    description="Build useful AI solutions.",
    status="published",
    platform="devpost",
    mode="online",
    deadline=None,
):
    return Hackathon(
        id=uuid4(),
        title=title,
        description=description,
        platform=platform,
        source_url=f"https://example.com/source/{uuid4()}",
        application_url="https://example.com/apply",
        registration_deadline=deadline,
        event_start=None,
        event_end=None,
        mode=mode,
        status=status,
        created_by=None,
        created_at=NOW,
        updated_at=NOW,
    )


def seed_hackathons(client_fixture, hackathons):
    _, session_factory = client_fixture
    with session_factory() as db:
        db.add_all(hackathons)
        db.commit()


def test_hackathon_endpoint_is_registered():
    schema = app.openapi()
    assert "get" in schema["paths"]["/api/v1/hackathons"]


def test_list_hackathons_returns_only_published_records(client):
    seed_hackathons(
        client,
        [
            make_hackathon("Published event"),
            make_hackathon("Draft event", status="draft"),
            make_hackathon("Archived event", status="archived"),
        ],
    )

    test_client, _ = client
    response = test_client.get("/api/v1/hackathons")

    assert response.status_code == 200
    items = response.json()["items"]
    assert [item["title"] for item in items] == ["Published event"]
    assert all(item["status"] == "published" for item in items)


def test_search_filters_hackathons(client):
    seed_hackathons(
        client,
        [
            make_hackathon(
                "Student AI Challenge",
                description="Create an intelligent solution.",
            ),
            make_hackathon(
                "Web Development Sprint",
                description="Build useful web applications.",
            ),
        ],
    )

    test_client, _ = client
    response = test_client.get(
        "/api/v1/hackathons",
        params={"search": "AI"},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 1
    assert [item["title"] for item in data["items"]] == [
        "Student AI Challenge"
    ]


def test_search_matches_description(client):
    seed_hackathons(
        client,
        [
            make_hackathon(
                "Student Innovation Challenge",
                description="Explore machine learning applications.",
            ),
            make_hackathon(
                "Web Development Sprint",
                description="Build useful web applications.",
            ),
        ],
    )

    test_client, _ = client
    response = test_client.get(
        "/api/v1/hackathons",
        params={"search": "machine learning"},
    )

    assert response.status_code == 200
    assert [item["title"] for item in response.json()["items"]] == [
        "Student Innovation Challenge"
    ]


def test_platform_filter(client):
    seed_hackathons(
        client,
        [
            make_hackathon("Devpost event", platform="devpost"),
            make_hackathon("Unstop event", platform="unstop"),
        ],
    )

    test_client, _ = client
    response = test_client.get(
        "/api/v1/hackathons",
        params={"platform": "unstop"},
    )

    assert response.status_code == 200
    assert [item["title"] for item in response.json()["items"]] == [
        "Unstop event"
    ]


def test_mode_filter(client):
    seed_hackathons(
        client,
        [
            make_hackathon("Online event", mode="online"),
            make_hackathon("Hybrid event", mode="hybrid"),
        ],
    )

    test_client, _ = client
    response = test_client.get(
        "/api/v1/hackathons",
        params={"mode": "hybrid"},
    )

    assert response.status_code == 200
    assert [item["title"] for item in response.json()["items"]] == [
        "Hybrid event"
    ]


def test_upcoming_only_excludes_past_deadlines(client):
    seed_hackathons(
        client,
        [
            make_hackathon(
                "Future event",
                deadline=NOW + timedelta(days=10),
            ),
            make_hackathon(
                "Past event",
                deadline=NOW - timedelta(days=10),
            ),
            make_hackathon("Unknown deadline"),
        ],
    )

    test_client, _ = client
    response = test_client.get(
        "/api/v1/hackathons",
        params={"upcoming_only": "true"},
    )

    assert response.status_code == 200
    assert [item["title"] for item in response.json()["items"]] == [
        "Future event"
    ]


@pytest.mark.parametrize(
    ("params", "message"),
    [
        ({"platform": "unsupported"}, "platform"),
        ({"mode": "unsupported"}, "mode"),
        ({"sort_by": "unsupported"}, "sort_by"),
        ({"sort_order": "sideways"}, "sort_order"),
    ],
)
def test_invalid_filters_return_422(client, params, message):
    test_client, _ = client
    response = test_client.get("/api/v1/hackathons", params=params)

    assert response.status_code == 422
    assert message in response.text


def test_pagination_returns_requested_page(client):
    seed_hackathons(
        client,
        [
            make_hackathon("Alpha"),
            make_hackathon("Bravo"),
            make_hackathon("Charlie"),
        ],
    )

    test_client, _ = client
    response = test_client.get(
        "/api/v1/hackathons",
        params={"sort_by": "title", "limit": 1, "offset": 1},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 3
    assert len(data["items"]) == 1
    assert data["items"][0]["title"] == "Bravo"
