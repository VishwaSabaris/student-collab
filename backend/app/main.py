from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from app.database import engine
from app.routers.auth import router as auth_router
from app.routers.hackathons import router as hackathons_router
from app.routers.learning_interests import router as learning_interests_router
from app.routers.profiles import router as profiles_router
from app.routers.projects import router as projects_router
from app.routers.skills import router as skills_router
from app.routers.students import router as students_router

app = FastAPI(
    title="Student Collab API",
    description=(
        "API for hackathon discovery, student collaboration, "
        "learning, mentorship, and community."
    ),
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(profiles_router)
app.include_router(projects_router)
app.include_router(learning_interests_router)
app.include_router(skills_router)
app.include_router(students_router)
app.include_router(hackathons_router)
app.include_router(auth_router)

@app.get("/", tags=["Root"])
def root() -> dict[str, str]:
    return {
        "message": "Welcome to the Student Collab API",
        "docs": "/docs",
    }

@app.get("/health", tags=["Health"])
def health_check() -> dict[str, str]:
    return {
        "status": "healthy",
        "service": "student-collab-api",
    }

@app.get("/health/db", tags=["Health"])
def database_health_check() -> dict[str, str]:
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return {
            "status": "healthy",
            "database": "connected",
        }
    except SQLAlchemyError:
        raise HTTPException(
            status_code=503,
            detail="Database connection failed.",
        ) from None
