import os
from pathlib import Path
from dotenv import load_dotenv
from sqlalchemy import URL, create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env")

# 1. Prefer standard cloud DATABASE_URL if present (Neon, Render, Supabase)
raw_db_url = os.getenv("DATABASE_URL")

if raw_db_url:
    # Ensure standard SQLAlchemy psycopg driver is specified
    if raw_db_url.startswith("postgresql://"):
        database_url = raw_db_url.replace("postgresql://", "postgresql+psycopg://", 1)
    else:
        database_url = raw_db_url
else:
    # 2. Fall back to local Docker individual parameters
    required_settings = (
        "POSTGRES_DB",
        "POSTGRES_USER",
        "POSTGRES_PASSWORD",
    )
    missing = [key for key in required_settings if not os.getenv(key)]
    if missing:
        raise RuntimeError(
            f"Missing required database settings: {', '.join(missing)} or DATABASE_URL"
        )
    database_url = URL.create(
        drivername="postgresql+psycopg",
        username=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
        host=os.getenv("POSTGRES_HOST", "localhost"),
        port=int(os.getenv("POSTGRES_PORT", "5433")),
        database=os.environ["POSTGRES_DB"],
    )

engine = create_engine(
    database_url,
    pool_pre_ping=True,
    pool_recycle=1800,
)

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
)

class Base(DeclarativeBase):
    pass
