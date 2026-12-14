from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.learning_interest import LearningInterest
from app.models.student_profile import StudentProfile
from app.models.student_project import StudentProject
from app.models.student_skill import StudentSkill
from app.models.team import Team, TeamMember
from app.models.team_invitation import TeamInvitation
from app.models.user import User
from app.schemas.matching import (
    TeammateRecommendation,
    TeammateRecommendationListResponse,
)
from app.schemas.student_discovery import (
    DiscoveredLearningInterest,
    DiscoveredProject,
    DiscoveredSkill,
)

DOMAIN_KEYWORDS: dict[str, tuple[str, ...]] = {
    "frontend": (
        "react",
        "vue",
        "angular",
        "next",
        "tailwind",
        "css",
        "html",
        "javascript",
        "typescript",
        "svelte",
        "ui",
    ),
    "backend": (
        "python",
        "fastapi",
        "django",
        "node",
        "express",
        "sql",
        "postgres",
        "mongodb",
        "docker",
        "aws",
        "kubernetes",
        "go",
        "java",
        "redis",
    ),
    "ai": (
        "machine learning",
        "ml",
        "ai",
        "deep learning",
        "pytorch",
        "tensorflow",
        "llm",
        "langchain",
        "nlp",
        "computer vision",
        "pandas",
        "data science",
    ),
    "design": (
        "figma",
        "ux",
        "design",
        "prototyping",
        "product",
        "pitching",
        "presentation",
        "branding",
    ),
    "mobile": ("flutter", "react native", "kotlin", "swift", "android", "ios"),
}

DOMAIN_LABELS: dict[str, str] = {
    "frontend": "Frontend Engineering",
    "backend": "Backend & Cloud",
    "ai": "AI / Machine Learning",
    "design": "UI/UX & Product Design",
    "mobile": "Mobile Development",
}


def _infer_domains(texts: list[str]) -> set[str]:
    lowered = [t.lower() for t in texts if t]
    found: set[str] = set()
    for domain, kws in DOMAIN_KEYWORDS.items():
        if any(any(kw in item for kw in kws) for item in lowered):
            found.add(domain)
    return found


def recommend_teammates(
    db: Session,
    current_user: User,
    team_id: UUID | None = None,
    domain: str | None = None,
    department: str | None = None,
    skill: str | None = None,
    limit: int = 12,
    offset: int = 0,
) -> TeammateRecommendationListResponse:
    excluded_user_ids: set[UUID] = {current_user.id}
    pending_invitee_ids: set[UUID] = set()
    base_skill_names: list[str] = []
    team_missing_domains: list[str] = []

    if team_id is not None:
        team = db.get(Team, team_id)
        if team is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Team not found.",
            )
        member_ids = list(
            db.scalars(
                select(TeamMember.user_id).where(TeamMember.team_id == team_id)
            ).all()
        )
        excluded_user_ids.update(member_ids)
        pending_invitee_ids.update(
            db.scalars(
                select(TeamInvitation.invitee_id).where(
                    TeamInvitation.team_id == team_id,
                    TeamInvitation.status == "pending",
                )
            ).all()
        )
        team_skills = db.scalars(
            select(StudentSkill.name).where(StudentSkill.user_id.in_(member_ids))
        ).all()
        base_skill_names = list(team_skills)
    else:
        base_skill_names = list(
            db.scalars(
                select(StudentSkill.name).where(StudentSkill.user_id == current_user.id)
            ).all()
        )

    covered_domains = _infer_domains(base_skill_names)
    core_domains = ["frontend", "backend", "ai", "design"]
    missing_domain_keys = [d for d in core_domains if d not in covered_domains]
    team_missing_domains = [DOMAIN_LABELS[d] for d in missing_domain_keys]

    my_interests = {
        t.lower()
        for t in db.scalars(
            select(LearningInterest.topic).where(
                LearningInterest.user_id == current_user.id
            )
        ).all()
    }

    profile_stmt = (
        select(StudentProfile)
        .join(User, User.id == StudentProfile.user_id)
        .where(
            User.is_active.is_(True),
            StudentProfile.user_id.notin_(excluded_user_ids),
        )
    )
    if department and department.strip():
        profile_stmt = profile_stmt.where(
            StudentProfile.department.ilike(f"%{department.strip()}%")
        )

    profiles = list(db.scalars(profile_stmt).all())
    if not profiles:
        return TeammateRecommendationListResponse(
            team_id=team_id,
            team_missing_domains=team_missing_domains,
            items=[],
            total=0,
            limit=limit,
            offset=offset,
        )

    candidate_ids = [p.user_id for p in profiles]
    skills_by_user: dict[UUID, list[StudentSkill]] = {}
    for s in db.scalars(
        select(StudentSkill).where(StudentSkill.user_id.in_(candidate_ids))
    ).all():
        skills_by_user.setdefault(s.user_id, []).append(s)

    projects_by_user: dict[UUID, list[StudentProject]] = {}
    for p in db.scalars(
        select(StudentProject).where(StudentProject.user_id.in_(candidate_ids))
    ).all():
        projects_by_user.setdefault(p.user_id, []).append(p)

    interests_by_user: dict[UUID, list[LearningInterest]] = {}
    for li in db.scalars(
        select(LearningInterest).where(LearningInterest.user_id.in_(candidate_ids))
    ).all():
        interests_by_user.setdefault(li.user_id, []).append(li)

    # Active team membership count per candidate (for availability factor)
    team_counts: dict[UUID, int] = {}
    for uid in db.scalars(
        select(TeamMember.user_id).where(TeamMember.user_id.in_(candidate_ids))
    ).all():
        team_counts[uid] = team_counts.get(uid, 0) + 1

    base_skill_lower = {s.lower() for s in base_skill_names}
    scored: list[TeammateRecommendation] = []

    for profile in profiles:
        cand_skills = skills_by_user.get(profile.user_id, [])
        cand_projects = projects_by_user.get(profile.user_id, [])
        cand_interests = interests_by_user.get(profile.user_id, [])
        cand_skill_names = [s.name for s in cand_skills]

        if skill and skill.strip():
            needle = skill.strip().lower()
            if not any(needle in s.lower() for s in cand_skill_names):
                continue

        cand_domains = _infer_domains(
            cand_skill_names
            + [li.topic for li in cand_interests]
            + [p.technologies for p in cand_projects]
        )

        if domain and domain.strip():
            dom_key = domain.strip().lower()
            if dom_key not in cand_domains:
                continue

        # 1. Complementary skills (35%)
        complementary = [
            s.name for s in cand_skills if s.name.lower() not in base_skill_lower
        ]
        filled_gaps = [d for d in missing_domain_keys if d in cand_domains]
        if missing_domain_keys:
            gap_ratio = len(filled_gaps) / len(missing_domain_keys)
        else:
            gap_ratio = min(1.0, len(complementary) / 3.0) if cand_skills else 0.0
        comp_ratio = min(1.0, len(complementary) / 4.0) if cand_skills else 0.0
        skill_compat = round((0.7 * gap_ratio + 0.3 * comp_ratio) * 100)

        # 2. Domain compatibility (25%)
        if cand_domains:
            domain_compat = round(
                (
                    len(cand_domains & (set(missing_domain_keys) | covered_domains))
                    / max(1, len(cand_domains))
                )
                * 100
            )
        else:
            domain_compat = 40 if profile.department else 20

        # 3. Learning interests (15%)
        cand_interest_lower = {li.topic.lower() for li in cand_interests}
        if my_interests and cand_interest_lower:
            overlap = len(my_interests & cand_interest_lower)
            interest_score = min(100, 40 + overlap * 30)
        elif cand_interest_lower:
            interest_score = 60
        else:
            interest_score = 25

        # 4. Experience & project relevance (15%)
        adv_count = sum(1 for s in cand_skills if s.proficiency == "advanced")
        inter_count = sum(1 for s in cand_skills if s.proficiency == "intermediate")
        exp_raw = min(100, len(cand_projects) * 30 + adv_count * 20 + inter_count * 10)
        exp_score = exp_raw if (cand_projects or cand_skills) else 20

        # 5. Availability (10%)
        current_teams = team_counts.get(profile.user_id, 0)
        avail_score = max(20, 100 - current_teams * 25)

        overall = round(
            0.35 * skill_compat
            + 0.25 * domain_compat
            + 0.15 * interest_score
            + 0.15 * exp_score
            + 0.10 * avail_score
        )

        reasons: list[str] = []
        if filled_gaps:
            gap_names = ", ".join(DOMAIN_LABELS[d] for d in filled_gaps)
            reasons.append(f"Covers missing team skill gaps: {gap_names}")
        if complementary:
            reasons.append(
                f"Brings complementary skills: {', '.join(complementary[:4])}"
            )
        if cand_projects:
            reasons.append(f"Has {len(cand_projects)} documented portfolio project(s)")
        if not reasons:
            reasons.append("Active student profile open for hackathon collaboration")

        scored.append(
            TeammateRecommendation(
                user_id=profile.user_id,
                full_name=profile.full_name,
                college=profile.college,
                department=profile.department,
                year_of_study=profile.year_of_study,
                bio=profile.bio,
                github_url=profile.github_url,
                linkedin_url=profile.linkedin_url,
                skills=[DiscoveredSkill.model_validate(s) for s in cand_skills],
                projects=[DiscoveredProject.model_validate(p) for p in cand_projects],
                learning_interests=[
                    DiscoveredLearningInterest.model_validate(li)
                    for li in cand_interests
                ],
                compatibility_score=overall,
                skill_compatibility=skill_compat,
                domain_compatibility=domain_compat,
                experience_relevance=exp_score,
                complementary_skills=complementary[:8],
                missing_skills_contributed=[DOMAIN_LABELS[d] for d in filled_gaps],
                recommendation_reasons=reasons,
                invite_eligible=profile.user_id not in pending_invitee_ids,
            )
        )

    scored.sort(key=lambda r: (-r.compatibility_score, r.full_name.lower()))
    total = len(scored)
    return TeammateRecommendationListResponse(
        team_id=team_id,
        team_missing_domains=team_missing_domains,
        items=scored[offset : offset + limit],
        total=total,
        limit=limit,
        offset=offset,
    )
