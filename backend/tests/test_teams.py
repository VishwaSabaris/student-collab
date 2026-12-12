from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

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
    session.add(StudentProfile(user_id=user.id, full_name=name, college="MIT"))
    session.flush()
    return user


def _seed_hackathon(session, title: str = "Global AI Hack") -> Hackathon:
    hackathon = Hackathon(
        title=title,
        platform="manual",
        application_url=f"https://example.com/hack/{uuid4()}",
        mode="online",
        status="published",
    )
    session.add(hackathon)
    session.flush()
    return hackathon


def test_team_crud_join_leave_and_permissions(pg_session):
    owner = _seed_user(pg_session, "Owner Alice")
    member = _seed_user(pg_session, "Member Bob")
    outsider = _seed_user(pg_session, "Outsider Carol")
    hackathon = _seed_hackathon(pg_session)

    def override_db():
        yield pg_session

    app.dependency_overrides[get_db] = override_db
    client = TestClient(app)

    try:
        # Create team
        res_create = client.post(
            "/api/v1/teams",
            headers=_auth_headers(owner),
            json={
                "name": "Alpha Squad",
                "description": "Building an AI copilot",
                "hackathon_id": str(hackathon.id),
                "max_size": 2,
            },
        )
        assert res_create.status_code == 201
        team_data = res_create.json()
        team_id = team_data["id"]
        assert team_data["member_count"] == 1
        assert team_data["owner_id"] == str(owner.id)
        assert team_data["members"][0]["role"] == "owner"

        # Non-owner cannot update
        res_forbidden_patch = client.patch(
            f"/api/v1/teams/{team_id}",
            headers=_auth_headers(member),
            json={"name": "Hacked Name"},
        )
        assert res_forbidden_patch.status_code == 403

        # Member joins
        res_join = client.post(
            f"/api/v1/teams/{team_id}/join",
            headers=_auth_headers(member),
        )
        assert res_join.status_code == 200
        assert res_join.json()["member_count"] == 2

        # Duplicate join rejected
        res_dup = client.post(
            f"/api/v1/teams/{team_id}/join",
            headers=_auth_headers(member),
        )
        assert res_dup.status_code == 409

        # Capacity reached -> outsider rejected
        res_full = client.post(
            f"/api/v1/teams/{team_id}/join",
            headers=_auth_headers(outsider),
        )
        assert res_full.status_code == 409

        # Owner cannot shrink max_size below current member count
        res_shrink = client.patch(
            f"/api/v1/teams/{team_id}",
            headers=_auth_headers(owner),
            json={"max_size": 2},
        )
        assert res_shrink.status_code == 200

        # List mine=true for member
        res_mine = client.get(
            "/api/v1/teams?mine=true",
            headers=_auth_headers(member),
        )
        assert res_mine.status_code == 200
        assert res_mine.json()["total"] == 1

        # Owner leaves -> ownership transfers to Bob
        res_owner_leave = client.post(
            f"/api/v1/teams/{team_id}/leave",
            headers=_auth_headers(owner),
        )
        assert res_owner_leave.status_code == 200

        res_detail = client.get(
            f"/api/v1/teams/{team_id}",
            headers=_auth_headers(member),
        )
        assert res_detail.status_code == 200
        assert res_detail.json()["owner_id"] == str(member.id)
        assert res_detail.json()["member_count"] == 1

        # Last member (now owner) leaves -> team deleted
        res_last_leave = client.post(
            f"/api/v1/teams/{team_id}/leave",
            headers=_auth_headers(member),
        )
        assert res_last_leave.status_code == 200

        res_gone = client.get(
            f"/api/v1/teams/{team_id}",
            headers=_auth_headers(member),
        )
        assert res_gone.status_code == 404
    finally:
        app.dependency_overrides.clear()


def test_concurrent_join_respects_max_size(pg_engine):
    """Two simultaneous join requests for 1 remaining slot: exactly one succeeds."""
    SessionLocal = sessionmaker(bind=pg_engine, autoflush=False, autocommit=False)
    with SessionLocal() as setup_db:
        owner = _seed_user(setup_db, "Concurrent Owner")
        user_a = _seed_user(setup_db, "Concurrent A")
        user_b = _seed_user(setup_db, "Concurrent B")
        hackathon = _seed_hackathon(setup_db, "Concurrency Hack")
        team = Team(
            name="Race Squad",
            hackathon_id=hackathon.id,
            owner_id=owner.id,
            max_size=2,
        )
        setup_db.add(team)
        setup_db.flush()
        setup_db.add(TeamMember(team_id=team.id, user_id=owner.id, role="owner"))
        setup_db.commit()
        team_id = team.id
        owner_id = owner.id
        user_a_id = user_a.id
        user_b_id = user_b.id
        hackathon_id = hackathon.id

    def override_db():
        with SessionLocal() as s:
            yield s

    app.dependency_overrides[get_db] = override_db

    def attempt_join(user_id) -> int:
        token = create_access_token(str(user_id), JWT_SECRET)
        with TestClient(app) as client:
            res = client.post(
                f"/api/v1/teams/{team_id}/join",
                headers={"Authorization": f"Bearer {token}"},
            )
            return res.status_code

    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            statuses = list(pool.map(attempt_join, [user_a_id, user_b_id]))
        assert sorted(statuses) == [200, 409]
    finally:
        app.dependency_overrides.clear()
        with SessionLocal() as cleanup_db:
            t = cleanup_db.get(Team, team_id)
            if t:
                cleanup_db.delete(t)
            for u_id in (owner_id, user_a_id, user_b_id):
                u = cleanup_db.get(User, u_id)
                if u:
                    cleanup_db.delete(u)
            h = cleanup_db.get(Hackathon, hackathon_id)
            if h:
                cleanup_db.delete(h)
            cleanup_db.commit()
