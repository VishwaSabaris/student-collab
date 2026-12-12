import os
import subprocess
import sys
from pathlib import Path

from sqlalchemy import create_engine, inspect, text

from app.database import Base
from tests.db_utils import get_test_database_url

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def test_alembic_upgrade_and_downgrade():
    url = get_test_database_url()
    if str(url) == "sqlite://":
        return

    env = os.environ.copy()
    if os.getenv("TEST_DATABASE_URL"):
        env["DATABASE_URL"] = os.environ["TEST_DATABASE_URL"]
    else:
        env["DATABASE_URL"] = ""
        env["POSTGRES_DB"] = os.getenv("POSTGRES_TEST_DB", "student_collab_test")

    alembic_bin = str(Path(sys.executable).parent / "alembic")

    def run_alembic(*args: str) -> None:
        result = subprocess.run(
            [alembic_bin, *args],
            cwd=str(PROJECT_ROOT),
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        assert result.returncode == 0, (
            f"alembic {' '.join(args)} failed:\n{result.stdout}\n{result.stderr}"
        )

    engine = create_engine(url)
    try:
        Base.metadata.drop_all(bind=engine)
        with engine.begin() as conn:
            conn.execute(text("DROP TABLE IF EXISTS alembic_version"))

        run_alembic("upgrade", "head")

        inspector = inspect(engine)
        tables = set(inspector.get_table_names())
        assert {
            "users",
            "student_profiles",
            "student_skills",
            "learning_interests",
            "student_projects",
            "hackathons",
            "teams",
            "team_members",
            "team_invitations",
            "team_messages",
            "project_ideas",
            "password_reset_tokens",
            "community_posts",
            "community_comments",
            "notifications",
            "notification_preferences",
            "email_verification_tokens",
            "saved_hackathons",
            "community_reactions",
            "community_reports",
        }.issubset(tables)

        run_alembic("downgrade", "base")
        inspector = inspect(engine)
        tables_after_downgrade = set(inspector.get_table_names())
        assert "users" not in tables_after_downgrade
        assert "hackathons" not in tables_after_downgrade

        run_alembic("upgrade", "head")
    finally:
        engine.dispose()
