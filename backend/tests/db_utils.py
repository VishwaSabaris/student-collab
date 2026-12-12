import os
from collections.abc import Generator
from pathlib import Path

import pytest
from dotenv import load_dotenv
from sqlalchemy import URL, create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.database import Base

PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env")


def get_test_database_url() -> str | URL:
    """Return an isolated test database URL, never the development database."""
    if os.getenv("TEST_DATABASE_URL"):
        url = os.environ["TEST_DATABASE_URL"]
        if url.startswith("postgres://"):
            return url.replace("postgres://", "postgresql+psycopg://", 1)
        if url.startswith("postgresql://"):
            return url.replace("postgresql://", "postgresql+psycopg://", 1)
        return url

    if os.getenv("POSTGRES_USER") and os.getenv("POSTGRES_PASSWORD"):
        test_db_name = os.getenv("POSTGRES_TEST_DB", "student_collab_test")
        return URL.create(
            drivername="postgresql+psycopg",
            username=os.environ["POSTGRES_USER"],
            password=os.environ["POSTGRES_PASSWORD"],
            host=os.getenv("POSTGRES_HOST", "localhost"),
            port=int(os.getenv("POSTGRES_PORT", "5433")),
            database=test_db_name,
        )

    return "sqlite://"


@pytest.fixture(scope="module")
def pg_engine() -> Generator[Engine, None, None]:
    url = get_test_database_url()
    engine = create_engine(url, pool_pre_ping=True)
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    try:
        yield engine
    finally:
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture()
def pg_session(pg_engine: Engine) -> Generator[Session, None, None]:
    """Provide a database session wrapped in a rolled-back transaction."""
    connection = pg_engine.connect()
    transaction = connection.begin()
    testing_session_local = sessionmaker(
        bind=connection,
        autoflush=False,
        autocommit=False,
        join_transaction_mode="create_savepoint",
    )
    session = testing_session_local()
    try:
        yield session
    finally:
        session.close()
        if transaction.is_active:
            transaction.rollback()
        connection.close()
