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


def test_team_chat_and_project_ideas_access_and_crud(pg_session):
    owner = _seed_user(pg_session, "Team Owner")
    member = _seed_user(pg_session, "Team Member")
    outsider = _seed_user(pg_session, "Outsider")

    hackathon = Hackathon(
        title="Workspace Hack",
        platform="manual",
        application_url=f"https://example.com/hack/{uuid4()}",
        mode="online",
        status="published",
    )
    pg_session.add(hackathon)
    pg_session.flush()

    team = Team(
        name="Workspace Squad",
        hackathon_id=hackathon.id,
        owner_id=owner.id,
        max_size=4,
    )
    pg_session.add(team)
    pg_session.flush()
    pg_session.add_all(
        [
            TeamMember(team_id=team.id, user_id=owner.id, role="owner"),
            TeamMember(team_id=team.id, user_id=member.id, role="member"),
        ]
    )
    pg_session.flush()

    def override_db():
        yield pg_session

    app.dependency_overrides[get_db] = override_db
    client = TestClient(app)

    try:
        # Outsider blocked from reading or posting messages
        assert (
            client.get(
                f"/api/v1/teams/{team.id}/messages",
                headers=_auth_headers(outsider),
            ).status_code
            == 403
        )
        assert (
            client.post(
                f"/api/v1/teams/{team.id}/messages",
                headers=_auth_headers(outsider),
                json={"content": "Sneaky message"},
            ).status_code
            == 403
        )

        # Member sends message, owner reads it
        res_msg = client.post(
            f"/api/v1/teams/{team.id}/messages",
            headers=_auth_headers(member),
            json={"content": "Hey team, ready to build!"},
        )
        assert res_msg.status_code == 201
        assert res_msg.json()["sender_name"] == "Team Member"

        res_hist = client.get(
            f"/api/v1/teams/{team.id}/messages",
            headers=_auth_headers(owner),
        )
        assert res_hist.status_code == 200
        assert len(res_hist.json()) == 1
        assert res_hist.json()[0]["content"] == "Hey team, ready to build!"

        # Outsider blocked from ideas
        assert (
            client.get(
                f"/api/v1/teams/{team.id}/ideas",
                headers=_auth_headers(outsider),
            ).status_code
            == 403
        )

        # Member creates project idea
        res_idea = client.post(
            f"/api/v1/teams/{team.id}/ideas",
            headers=_auth_headers(member),
            json={
                "title": "AI Study Buddy",
                "description": "Matches students for hackathons",
                "tech_stack": "React, FastAPI, PostgreSQL",
            },
        )
        assert res_idea.status_code == 201
        idea_id = res_idea.json()["id"]

        # Owner can update/select idea
        res_patch = client.patch(
            f"/api/v1/teams/{team.id}/ideas/{idea_id}",
            headers=_auth_headers(owner),
            json={"status": "selected"},
        )
        assert res_patch.status_code == 200
        assert res_patch.json()["status"] == "selected"

        # Creator can delete idea
        res_del = client.delete(
            f"/api/v1/teams/{team.id}/ideas/{idea_id}",
            headers=_auth_headers(member),
        )
        assert res_del.status_code == 204
    finally:
        app.dependency_overrides.clear()
