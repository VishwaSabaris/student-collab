from datetime import UTC, datetime
from uuid import uuid4

from fastapi.testclient import TestClient

from app.core.dependencies import get_current_user, get_db
from app.main import app
from app.models.student_project import StudentProject
from app.models.user import User

NOW = datetime.now(UTC)


class FakeResult:
    def __init__(self, items):
        self.items = items

    def all(self):
        return self.items


class FakeSession:
    def __init__(self):
        self.projects = []
        self.added = None
        self.deleted = None
        self.committed = False

    def add(self, instance):
        self.added = instance

    def commit(self):
        if (
            isinstance(self.added, StudentProject)
            and self.added not in self.projects
        ):
            self.projects.append(self.added)
        self.committed = True

    def refresh(self, instance):
        if isinstance(instance, StudentProject):
            if instance.id is None:
                instance.id = uuid4()
            instance.created_at = NOW
            instance.updated_at = NOW

    def delete(self, instance):
        self.deleted = instance

    def scalar(self, statement):
        params = statement.compile().params
        project_id = next(
            value for key, value in params.items() if key.startswith("id_")
        )
        user_id = next(
            value for key, value in params.items() if key.startswith("user_id_")
        )

        for project in self.projects:
            if project.id == project_id and project.user_id == user_id:
                return project
        return None

    def scalars(self, statement):
        params = statement.compile().params
        user_id = next(
            value for key, value in params.items() if key.startswith("user_id_")
        )
        items = sorted(
            [project for project in self.projects if project.user_id == user_id],
            key=lambda project: project.created_at,
            reverse=True,
        )
        return FakeResult(items)


def make_user():
    user = User(
        email=f"{uuid4()}@example.com",
        password_hash="test-hash",
        is_active=True,
    )
    user.id = uuid4()
    user.created_at = NOW
    user.updated_at = NOW
    return user


def make_project(user_id, title="Student Collab"):
    return StudentProject(
        id=uuid4(),
        user_id=user_id,
        title=title,
        description="A platform for finding hackathon teammates.",
        technologies="Python, FastAPI, PostgreSQL",
        github_url="https://github.com/example/student-collab",
        live_url=None,
        created_at=NOW,
        updated_at=NOW,
    )


def setup_client(user=None, session=None):
    user = user or make_user()
    session = session or FakeSession()

    def override_current_user():
        return user

    def override_db():
        yield session

    app.dependency_overrides[get_current_user] = override_current_user
    app.dependency_overrides[get_db] = override_db

    return TestClient(app), user, session


client = TestClient(app)


def teardown_function():
    app.dependency_overrides.clear()


def test_create_project():
    client, user, session = setup_client()

    response = client.post(
        "/api/v1/projects",
        json={
            "title": "  Student Collab  ",
            "description": "Find hackathon teammates.",
            "technologies": "Python, FastAPI",
            "github_url": "https://github.com/example/student-collab",
        },
    )

    assert response.status_code == 201
    assert response.json()["title"] == "Student Collab"
    assert response.json()["user_id"] == str(user.id)
    assert session.committed


def test_list_projects_only_returns_current_users_projects():
    client, user, session = setup_client()
    session.projects.extend(
        [make_project(user.id), make_project(uuid4(), "Private project")]
    )

    response = client.get("/api/v1/projects")

    assert response.status_code == 200
    assert [item["title"] for item in response.json()] == ["Student Collab"]


def test_read_project():
    client, user, session = setup_client()
    project = make_project(user.id)
    session.projects.append(project)

    response = client.get(f"/api/v1/projects/{project.id}")

    assert response.status_code == 200
    assert response.json()["id"] == str(project.id)


def test_update_project():
    client, user, session = setup_client()
    project = make_project(user.id)
    session.projects.append(project)

    response = client.patch(
        f"/api/v1/projects/{project.id}",
        json={"title": "Updated Project"},
    )

    assert response.status_code == 200
    assert response.json()["title"] == "Updated Project"
    assert session.committed


def test_delete_project():
    client, user, session = setup_client()
    project = make_project(user.id)
    session.projects.append(project)

    response = client.delete(f"/api/v1/projects/{project.id}")

    assert response.status_code == 204
    assert session.deleted is project
    assert session.committed


def test_user_cannot_read_another_users_project():
    client, _, session = setup_client()
    project = make_project(uuid4())
    session.projects.append(project)

    response = client.get(f"/api/v1/projects/{project.id}")

    assert response.status_code == 404


def test_user_cannot_update_another_users_project():
    client, _, session = setup_client()
    project = make_project(uuid4())
    session.projects.append(project)

    response = client.patch(
        f"/api/v1/projects/{project.id}",
        json={"title": "Unauthorized"},
    )

    assert response.status_code == 404
    assert not session.committed


def test_user_cannot_delete_another_users_project():
    client, _, session = setup_client()
    project = make_project(uuid4())
    session.projects.append(project)

    response = client.delete(f"/api/v1/projects/{project.id}")

    assert response.status_code == 404
    assert session.deleted is None


def test_create_project_rejects_blank_title():
    client, _, _ = setup_client()

    response = client.post(
        "/api/v1/projects",
        json={
            "title": "   ",
            "description": "A project description",
            "technologies": "Python",
        },
    )

    assert response.status_code == 422


def test_update_project_rejects_empty_payload():
    client, user, session = setup_client()
    project = make_project(user.id)
    session.projects.append(project)

    response = client.patch(f"/api/v1/projects/{project.id}", json={})

    assert response.status_code == 422


def test_read_missing_project_returns_404():
    client, _, _ = setup_client()

    response = client.get(f"/api/v1/projects/{uuid4()}")

    assert response.status_code == 404


def test_projects_endpoint_requires_authentication():
    app.dependency_overrides.clear()

    response = client.get("/api/v1/projects")

    assert response.status_code == 401
