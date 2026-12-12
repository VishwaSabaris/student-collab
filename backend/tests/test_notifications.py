from datetime import UTC, datetime, timedelta
from uuid import uuid4

from fastapi.testclient import TestClient

from app.core.config import JWT_SECRET
from app.core.dependencies import get_db
from app.core.security import create_access_token, hash_password
from app.main import app
from app.models.hackathon import Hackathon
from app.models.student_profile import StudentProfile
from app.models.team import Team, TeamMember
from app.models.user import User
from app.services.notification_service import dispatch_deadline_reminders


def _auth_headers(user: User) -> dict[str, str]:
    token = create_access_token(str(user.id), JWT_SECRET)
    return {"Authorization": f"Bearer {token}"}


def _seed_user(session, name: str) -> User:
    user = User(
        email=f"{name.lower().replace(' ', '-')}-{uuid4()}@example.com",
        password_hash=hash_password("StrongPass123!"),
        is_active=True,
    )
    session.add(user)
    session.flush()
    session.add(StudentProfile(user_id=user.id, full_name=name))
    session.flush()
    return user


def test_notifications_lifecycle_privacy_preferences_and_deadlines(pg_session):
    alice = _seed_user(pg_session, "Alice")
    bob = _seed_user(pg_session, "Bob")

    hackathon = Hackathon(
        title="Deadline Hack",
        platform="manual",
        application_url=f"https://example.com/hack/{uuid4()}",
        mode="online",
        status="published",
        registration_deadline=datetime.now(UTC) + timedelta(hours=12),
    )
    pg_session.add(hackathon)
    pg_session.flush()

    team = Team(
        name="Notif Squad",
        hackathon_id=hackathon.id,
        owner_id=alice.id,
        max_size=4,
    )
    pg_session.add(team)
    pg_session.flush()
    pg_session.add(TeamMember(team_id=team.id, user_id=alice.id, role="owner"))
    pg_session.flush()

    def override_db():
        yield pg_session

    app.dependency_overrides[get_db] = override_db
    client = TestClient(app)

    try:
        # Sending invitation triggers notification for Bob
        res_inv = client.post(
            "/api/v1/invitations",
            headers=_auth_headers(alice),
            json={"team_id": str(team.id), "invitee_id": str(bob.id)},
        )
        assert res_inv.status_code == 201

        res_bob_notifs = client.get("/api/v1/notifications", headers=_auth_headers(bob))
        assert res_bob_notifs.status_code == 200
        assert res_bob_notifs.json()["unread_count"] == 1
        notif_id = res_bob_notifs.json()["items"][0]["id"]

        # Alice cannot read or mark Bob's notification
        assert (
            client.patch(
                f"/api/v1/notifications/{notif_id}/read",
                headers=_auth_headers(alice),
            ).status_code
            == 403
        )

        # Bob marks notification read
        res_read = client.patch(
            f"/api/v1/notifications/{notif_id}/read",
            headers=_auth_headers(bob),
        )
        assert res_read.status_code == 200
        assert res_read.json()["is_read"] is True

        # Deadline reminder job creates 1 notification for Alice and dedupes on re-run
        created_1 = dispatch_deadline_reminders(pg_session, hours_ahead=48)
        created_2 = dispatch_deadline_reminders(pg_session, hours_ahead=48)
        assert created_1 == 1
        assert created_2 == 0

        # Mark all read for Alice
        res_mark_all = client.post(
            "/api/v1/notifications/read-all", headers=_auth_headers(alice)
        )
        assert res_mark_all.status_code == 200
        assert res_mark_all.json()["marked_read"] >= 1

        # Preferences update disables community_events
        res_pref = client.put(
            "/api/v1/notifications/preferences",
            headers=_auth_headers(alice),
            json={"community_events": False},
        )
        assert res_pref.status_code == 200
        assert res_pref.json()["community_events"] is False
    finally:
        app.dependency_overrides.clear()
