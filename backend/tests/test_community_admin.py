from uuid import uuid4

from fastapi.testclient import TestClient

from app.core.config import JWT_SECRET
from app.core.dependencies import get_db
from app.core.security import create_access_token, hash_password
from app.main import app
from app.models.student_profile import StudentProfile
from app.models.user import User


def _auth_headers(user: User) -> dict[str, str]:
    token = create_access_token(str(user.id), JWT_SECRET)
    return {"Authorization": f"Bearer {token}"}


def _seed_user(session, name: str, is_admin: bool = False) -> User:
    user = User(
        email=f"{name.lower().replace(' ', '-')}-{uuid4()}@example.com",
        password_hash=hash_password("StrongPass123!"),
        is_active=True,
        is_admin=is_admin,
    )
    session.add(user)
    session.flush()
    session.add(StudentProfile(user_id=user.id, full_name=name))
    session.flush()
    return user


def test_community_posts_comments_and_admin_moderation(pg_session):
    alice = _seed_user(pg_session, "Alice")
    bob = _seed_user(pg_session, "Bob")
    admin = _seed_user(pg_session, "Admin", is_admin=True)

    def override_db():
        yield pg_session

    app.dependency_overrides[get_db] = override_db
    client = TestClient(app)

    try:
        # Alice creates a post
        res_post = client.post(
            "/api/v1/community/posts",
            headers=_auth_headers(alice),
            json={
                "title": "Looking for ML teammate",
                "content": "Building an open-source study assistant!",
                "category": "team_search",
            },
        )
        assert res_post.status_code == 201
        post_id = res_post.json()["id"]

        # Bob cannot edit Alice's post
        assert (
            client.patch(
                f"/api/v1/community/posts/{post_id}",
                headers=_auth_headers(bob),
                json={"title": "Hijacked"},
            ).status_code
            == 403
        )

        # Alice edits her post
        res_edit = client.patch(
            f"/api/v1/community/posts/{post_id}",
            headers=_auth_headers(alice),
            json={"title": "Looking for ML & Frontend teammates"},
        )
        assert res_edit.status_code == 200

        # Bob comments
        res_comment = client.post(
            f"/api/v1/community/posts/{post_id}/comments",
            headers=_auth_headers(bob),
            json={"content": "Count me in!"},
        )
        assert res_comment.status_code == 201
        comment_id = res_comment.json()["id"]

        # Bob reacts and reports
        res_react = client.post(
            f"/api/v1/community/posts/{post_id}/react",
            headers=_auth_headers(bob),
            json={"reaction_type": "celebrate"},
        )
        assert res_react.status_code == 200
        assert res_react.json()["reaction_type"] == "celebrate"

        res_report = client.post(
            f"/api/v1/community/posts/{post_id}/report",
            headers=_auth_headers(bob),
            json={"reason": "Spam check test"},
        )
        assert res_report.status_code == 201

        # Alice cannot delete Bob's comment
        assert (
            client.delete(
                f"/api/v1/community/comments/{comment_id}",
                headers=_auth_headers(alice),
            ).status_code
            == 403
        )

        # Non-admin blocked from admin endpoints
        assert (
            client.get("/api/v1/admin/stats", headers=_auth_headers(alice)).status_code
            == 403
        )
        assert (
            client.get("/api/v1/admin/users", headers=_auth_headers(alice)).status_code
            == 403
        )

        # Admin stats & user list
        res_stats = client.get("/api/v1/admin/stats", headers=_auth_headers(admin))
        assert res_stats.status_code == 200
        assert res_stats.json()["total_users"] >= 3

        res_users = client.get("/api/v1/admin/users", headers=_auth_headers(admin))
        assert res_users.status_code == 200
        assert res_users.json()["total"] >= 3

        # Admin cannot deactivate self
        assert (
            client.patch(
                f"/api/v1/admin/users/{admin.id}",
                headers=_auth_headers(admin),
                json={"is_active": False},
            ).status_code
            == 409
        )

        # Admin deactivates Bob
        res_deact = client.patch(
            f"/api/v1/admin/users/{bob.id}",
            headers=_auth_headers(admin),
            json={"is_active": False},
        )
        assert res_deact.status_code == 200
        assert res_deact.json()["is_active"] is False

        # Admin hides post -> disappears from public community list
        res_mod = client.patch(
            f"/api/v1/admin/community/posts/{post_id}/moderate",
            headers=_auth_headers(admin),
            json={"is_hidden": True},
        )
        assert res_mod.status_code == 200
        assert res_mod.json()["is_hidden"] is True

        res_public = client.get("/api/v1/community/posts", headers=_auth_headers(alice))
        assert all(p["id"] != post_id for p in res_public.json()["items"])

        # Admin can still see hidden post in admin list & delete comment
        res_admin_posts = client.get(
            "/api/v1/admin/community/posts", headers=_auth_headers(admin)
        )
        assert any(p["id"] == post_id for p in res_admin_posts.json()["items"])
        assert (
            client.delete(
                f"/api/v1/community/comments/{comment_id}",
                headers=_auth_headers(admin),
            ).status_code
            == 204
        )
    finally:
        app.dependency_overrides.clear()
