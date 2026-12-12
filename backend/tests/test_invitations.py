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
from app.models.team_invitation import TeamInvitation
from app.models.user import User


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


def _seed_team(session, owner: User, max_size: int = 2) -> Team:
    hackathon = Hackathon(
        title="Invite Hack",
        platform="manual",
        application_url=f"https://example.com/hack/{uuid4()}",
        mode="online",
        status="published",
    )
    session.add(hackathon)
    session.flush()

    team = Team(
        name="Invite Squad",
        hackathon_id=hackathon.id,
        owner_id=owner.id,
        max_size=max_size,
    )
    session.add(team)
    session.flush()
    session.add(TeamMember(team_id=team.id, user_id=owner.id, role="owner"))
    session.flush()
    return team


def test_invitation_lifecycle_accept_reject_cancel(pg_session):
    owner = _seed_user(pg_session, "Inviter")
    alice = _seed_user(pg_session, "Alice")
    bob = _seed_user(pg_session, "Bob")
    outsider = _seed_user(pg_session, "Outsider")
    team = _seed_team(pg_session, owner, max_size=2)

    def override_db():
        yield pg_session

    app.dependency_overrides[get_db] = override_db
    client = TestClient(app)

    try:
        # Outsider cannot invite on behalf of team
        res_outsider = client.post(
            "/api/v1/invitations",
            headers=_auth_headers(outsider),
            json={"team_id": str(team.id), "invitee_id": str(alice.id)},
        )
        assert res_outsider.status_code == 403

        # Send invitation to Alice
        res_send = client.post(
            "/api/v1/invitations",
            headers=_auth_headers(owner),
            json={
                "team_id": str(team.id),
                "invitee_id": str(alice.id),
                "message": "Join us for AI Hack!",
            },
        )
        assert res_send.status_code == 201
        inv_id = res_send.json()["id"]

        # Duplicate pending invitation rejected
        res_dup = client.post(
            "/api/v1/invitations",
            headers=_auth_headers(owner),
            json={"team_id": str(team.id), "invitee_id": str(alice.id)},
        )
        assert res_dup.status_code == 409

        # List sent & received
        assert (
            len(
                client.get(
                    "/api/v1/invitations/sent", headers=_auth_headers(owner)
                ).json()
            )
            == 1
        )
        assert (
            len(
                client.get(
                    "/api/v1/invitations/received", headers=_auth_headers(alice)
                ).json()
            )
            == 1
        )

        # Bob cannot accept Alice's invitation
        res_wrong = client.post(
            f"/api/v1/invitations/{inv_id}/accept",
            headers=_auth_headers(bob),
        )
        assert res_wrong.status_code == 403

        # Alice accepts -> joins team
        res_accept = client.post(
            f"/api/v1/invitations/{inv_id}/accept",
            headers=_auth_headers(alice),
        )
        assert res_accept.status_code == 200
        assert res_accept.json()["status"] == "accepted"

        # Cannot re-accept already processed invitation
        res_reaccept = client.post(
            f"/api/v1/invitations/{inv_id}/accept",
            headers=_auth_headers(alice),
        )
        assert res_reaccept.status_code == 409

        # Team is now full (max_size=2) -> sending to Bob fails
        res_full_send = client.post(
            "/api/v1/invitations",
            headers=_auth_headers(owner),
            json={"team_id": str(team.id), "invitee_id": str(bob.id)},
        )
        assert res_full_send.status_code == 409

        # Increase max_size to 3, send to Bob, then cancel
        client.patch(
            f"/api/v1/teams/{team.id}",
            headers=_auth_headers(owner),
            json={"max_size": 3},
        )
        res_bob = client.post(
            "/api/v1/invitations",
            headers=_auth_headers(owner),
            json={"team_id": str(team.id), "invitee_id": str(bob.id)},
        )
        assert res_bob.status_code == 201
        bob_inv_id = res_bob.json()["id"]

        res_cancel = client.post(
            f"/api/v1/invitations/{bob_inv_id}/cancel",
            headers=_auth_headers(owner),
        )
        assert res_cancel.status_code == 200
        assert res_cancel.json()["status"] == "cancelled"

        # Re-invite Bob and reject
        res_bob2 = client.post(
            "/api/v1/invitations",
            headers=_auth_headers(owner),
            json={"team_id": str(team.id), "invitee_id": str(bob.id)},
        )
        assert res_bob2.status_code == 201
        res_reject = client.post(
            f"/api/v1/invitations/{res_bob2.json()['id']}/reject",
            headers=_auth_headers(bob),
        )
        assert res_reject.status_code == 200
        assert res_reject.json()["status"] == "rejected"

        # Expired invitation cannot be accepted
        expired_inv = TeamInvitation(
            team_id=team.id,
            inviter_id=owner.id,
            invitee_id=bob.id,
            status="pending",
            expires_at=datetime.now(UTC) - timedelta(hours=1),
        )
        pg_session.add(expired_inv)
        pg_session.flush()
        res_expired = client.post(
            f"/api/v1/invitations/{expired_inv.id}/accept",
            headers=_auth_headers(bob),
        )
        assert res_expired.status_code == 409
    finally:
        app.dependency_overrides.clear()
