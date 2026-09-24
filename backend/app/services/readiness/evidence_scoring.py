"""
evidence_scoring.py — Auditable Project Complexity & Verification Scoring

Implements:
1. Verification multipliers (TPC_VERIFIED = 1.0, AUTO_VERIFIED = 0.8, UNVERIFIED = 0.4, REJECTED = 0.0)
2. Auditable project complexity mechanism (backend, database, auth, deployment, testing, architecture)
3. Single deep project priority over multiple trivial unverified projects
4. Internship verification weighting (VERIFIED = 1.0, UNVERIFIED = 0.4, REJECTED = 0.0)
5. GitHub project evidence linking
"""
from typing import Any

PROJECT_VERIFICATION_MULTIPLIERS = {
    "TPC_VERIFIED": 1.0,
    "AUTO_VERIFIED": 0.8,
    "UNVERIFIED": 0.4,
    "REJECTED": 0.0,
}

INTERNSHIP_VERIFICATION_MULTIPLIERS = {
    "VERIFIED": 1.0,
    "UNVERIFIED": 0.4,
    "REJECTED": 0.0,
}

# Known architectural tech categories for complexity analysis
TECH_CATEGORIES = {
    "database": {
        "postgresql", "postgres", "mysql", "mongodb", "mongo", "sqlite",
        "redis", "prisma", "sqlalchemy", "dynamodb", "cassandra", "supabase", "firestore"
    },
    "backend": {
        "fastapi", "express", "django", "flask", "spring", "spring boot",
        "nest", "nestjs", "node", "nodejs", "go", "golang", "gin", "fiber", "asp.net"
    },
    "auth": {
        "jwt", "oauth", "auth0", "firebase auth", "supabase auth", "passport", "bcrypt", "sessions"
    },
    "devops_testing": {
        "docker", "kubernetes", "k8s", "aws", "gcp", "azure", "vercel",
        "jest", "pytest", "cypress", "github actions", "ci/cd", "nginx"
    },
    "ai_ml": {
        "pytorch", "tensorflow", "scikit-learn", "sklearn", "huggingface", "transformers",
        "openai", "gemini", "langchain", "llama", "fastai", "opencv", "pandas", "numpy"
    }
}

TYPE_BASE_SCORES = {
    "FULL_STACK": 25.0,
    "SYSTEMS": 25.0,
    "ML": 25.0,
    "AI": 25.0,
    "BACKEND": 20.0,
    "MOBILE": 18.0,
    "FRONTEND": 15.0,
    "OTHER": 10.0,
}


def compute_project_complexity(project: dict[str, Any]) -> float:
    """
    Computes objective, auditable raw complexity score (0-100) based on
    technical indicators in the submission.
    """
    if project.get("complexity_score") is not None:
        try:
            return min(100.0, max(0.0, float(project["complexity_score"])))
        except (ValueError, TypeError):
            pass

    score = 0.0

    # 1. Project architectural type base
    ptype = (project.get("project_type") or "OTHER").upper()
    score += TYPE_BASE_SCORES.get(ptype, 10.0)

    # 2. Live deployment capability (critical for engineering readiness)
    if project.get("live_url"):
        score += 20.0

    # 3. Code repository availability
    if project.get("github_url"):
        score += 15.0

    # 4. Tech stack architectural breadth
    tech_stack = [str(t).lower().strip() for t in (project.get("tech_stack") or [])]
    matched_cats = set()
    for tech in tech_stack:
        for cat, keywords in TECH_CATEGORIES.items():
            if any(k in tech for k in keywords):
                matched_cats.add(cat)

    # Up to 20 points for architectural layers (5 pts per distinct layer)
    score += min(20.0, len(matched_cats) * 5.0)

    # 5. Technical description depth
    desc = (project.get("description") or "").strip()
    if len(desc) >= 120:
        score += 10.0
    elif len(desc) >= 50:
        score += 5.0

    # 6. Advanced integration bonus
    if "ai_ml" in matched_cats or "devops_testing" in matched_cats:
        score += 10.0

    return min(100.0, round(score, 1))


def score_projects_portfolio(projects: list[dict[str, Any]] | None) -> float | None:
    """
    Scores the student's project portfolio, incorporating:
    - Verification trust multipliers (TPC_VERIFIED 1.0, AUTO 0.8, UNVERIFIED 0.4, REJECTED 0.0)
    - Auditable project complexity
    - Single deep project priority over multiple trivial unverified projects
    """
    if not projects:
        return None

    valid_effective_scores = []

    for p in projects:
        raw_complexity = compute_project_complexity(p)

        # Determine verification status
        status = p.get("verification_status")
        if not status:
            status = "TPC_VERIFIED" if p.get("verified") else "UNVERIFIED"

        multiplier = PROJECT_VERIFICATION_MULTIPLIERS.get(status, 0.4)
        effective = raw_complexity * multiplier
        if multiplier > 0:
            valid_effective_scores.append(effective)

    if not valid_effective_scores:
        # Projects were submitted but all were rejected (multiplier 0)
        return 0.0

    valid_effective_scores.sort(reverse=True)
    top_project = valid_effective_scores[0]

    if len(valid_effective_scores) == 1:
        # Single project: slight diminishing factor, but high if deep and verified
        return min(100.0, round(top_project * 0.90, 1))

    # Multiple projects: primary deep project provides 75% of signal,
    # additional projects contribute up to 25%
    remaining_avg = sum(valid_effective_scores[1:]) / len(valid_effective_scores[1:])
    portfolio = (top_project * 0.75) + (remaining_avg * 0.25)
    return min(100.0, round(portfolio, 1))


def score_internships_portfolio(internships: list[dict[str, Any]] | None) -> float | None:
    """
    Scores internship experience with verification multiplier:
    - VERIFIED: 1.0
    - UNVERIFIED: 0.4
    - REJECTED: 0.0
    """
    if not internships:
        return None

    valid_effective_scores = []

    for item in internships:
        status = item.get("verification_status", "UNVERIFIED")
        multiplier = INTERNSHIP_VERIFICATION_MULTIPLIERS.get(status, 0.4)

        if multiplier <= 0:
            continue

        # Base duration score
        duration = item.get("duration_months") or 0.0
        try:
            duration = float(duration)
        except (ValueError, TypeError):
            duration = 0.0

        if duration >= 6.0:
            duration_score = 80.0
        elif duration >= 3.0:
            duration_score = 65.0
        elif duration >= 2.0:
            duration_score = 45.0
        elif duration >= 1.0:
            duration_score = 30.0
        else:
            duration_score = 15.0

        # Tech stack depth bonus (up to 20 pts)
        tech_count = len(item.get("tech_stack") or [])
        tech_score = min(20.0, tech_count * 5.0)

        raw_score = min(100.0, duration_score + tech_score)
        effective = raw_score * multiplier
        valid_effective_scores.append(effective)

    if not valid_effective_scores:
        return 0.0

    valid_effective_scores.sort(reverse=True)
    top_internship = valid_effective_scores[0]

    if len(valid_effective_scores) == 1:
        return min(100.0, round(top_internship * 0.90, 1))

    remaining_avg = sum(valid_effective_scores[1:]) / len(valid_effective_scores[1:])
    portfolio = (top_internship * 0.75) + (remaining_avg * 0.25)
    return min(100.0, round(portfolio, 1))
