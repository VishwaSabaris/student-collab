from uuid import uuid4

from fastapi.testclient import TestClient

from app.core.config import JWT_SECRET
from app.core.dependencies import get_db
from app.core.security import create_access_token, hash_password
from app.main import app
from app.models.hackathon import Hackathon
from app.models.learning_interest import LearningInterest
from app.models.student_profile import StudentProfile
from app.models.student_project import StudentProject
from app.models.student_skill import StudentSkill
from app.models.team import Team, TeamMember
from app.models.user import User


def _auth_headers(user: User) -> dict[str, str]:
    token = create_access_token(str(user.id), JWT_SECRET)
    return {"Authorization": f"Bearer {token}"}


def _seed_student(
    session,
    name: str,
    skills: list[str],
    department: str = "CS",
    is_active: bool = True,
) -> User:
    user = User(
        email=f"{name.lower().replace(' ', '-')}-{uuid4()}@example.com",
        password_hash=hash_password("StrongPass123!"),
        is_active=is_active,
    )
    session.add(user)
    session.flush()
    session.add(
        StudentProfile(
            user_id=user.id,
            full_name=name,
            college="MIT",
            department=department,
        )
    )
    for sk in skills:
        session.add(
            StudentSkill(
                user_id=user.id,
                name=sk,
                category="technical",
                proficiency="advanced",
            )
        )
    session.flush()
    return user


def test_matching_prioritizes_complementary_gap_fillers_and_excludes_members(
    pg_session,
):
    owner = _seed_student(pg_session, "Frontend Lead", ["React", "TypeScript"])
    ml_candidate = _seed_student(
        pg_session, "ML Candidate", ["PyTorch", "FastAPI", "Docker"], department="AI"
    )
    _seed_student(pg_session, "Another Frontend", ["React", "CSS"])
    _seed_student(pg_session, "Inactive ML", ["PyTorch"], is_active=False)

    pg_session.add(
        StudentProject(
            user_id=ml_candidate.id,
            title="RAG Copilot",
            description="LLM assistant",
            technologies="PyTorch, FastAPI",
        )
    )
    pg_session.add(
        LearningInterest(
            user_id=ml_candidate.id,
            topic="Distributed Systems",
            status="learning",
        )
    )

    hackathon = Hackathon(
        title="Match Hack",
        platform="manual",
        application_url=f"https://example.com/hack/{uuid4()}",
        mode="online",
        status="published",
    )
    pg_session.add(hackathon)
    pg_session.flush()

    team = Team(
        name="Frontend Team",
        hackathon_id=hackathon.id,
        owner_id=owner.id,
        max_size=4,
    )
    pg_session.add(team)
    pg_session.flush()
    pg_session.add(TeamMember(team_id=team.id, user_id=owner.id, role="owner"))
    pg_session.flush()

    def override_db():
        yield pg_session

    app.dependency_overrides[get_db] = override_db
    client = TestClient(app)

    try:
        res = client.get(
            f"/api/v1/matching/recommendations?team_id={team.id}",
            headers=_auth_headers(owner),
        )
        assert res.status_code == 200
        body = res.json()
        names = [item["full_name"] for item in body["items"]]
        assert "Frontend Lead" not in names
        assert "Inactive ML" not in names
        assert "ML Candidate" in names
        assert "Another Frontend" in names
        assert names.index("ML Candidate") < names.index("Another Frontend")

        top = body["items"][0]
        assert top["compatibility_score"] > 0
        assert len(top["missing_skills_contributed"]) >= 1
        assert len(top["recommendation_reasons"]) >= 1

        # Filter by domain=ai
        res_ai = client.get(
            f"/api/v1/matching/recommendations?team_id={team.id}&domain=ai",
            headers=_auth_headers(owner),
        )
        assert res_ai.status_code == 200
        assert [i["full_name"] for i in res_ai.json()["items"]] == ["ML Candidate"]
    finally:
        app.dependency_overrides.clear()
