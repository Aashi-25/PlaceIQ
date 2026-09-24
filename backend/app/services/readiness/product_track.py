"""Product Track Readiness Indicator.

Considers DSA/competitive coding, projects, internships, CS fundamentals,
OA coding performance, and open-source/GitHub evidence.

Does NOT use 10th/12th marks. Does NOT use CGPA directly.
Does NOT pretend to be ML prediction — clearly labeled HEURISTIC.
"""
from typing import Any

from app.services.readiness.config import PRODUCT_WEIGHTS, CONFIDENCE_THRESHOLDS


def compute(
    competitive_coding: dict[str, Any] | None,
    github_evidence: dict[str, Any] | None,
    projects: list[dict] | None,
    internships: list[dict] | None,
    skill_assessment: dict[str, Any] | None,
    oa_clearance_rate: float | None,
) -> dict[str, Any]:
    """Compute product track readiness indicator.

    Returns:
        {
            "status": "HEURISTIC",
            "score": 76,
            "confidence": "MEDIUM",
            "components": [...],
            "label": "Product Readiness Indicator"
        }
    """
    components = []
    available_count = 0

    # 1. DSA / Competitive Coding
    cc_score = None
    if competitive_coding and competitive_coding.get("score") is not None:
        cc_score = competitive_coding["score"]
    if cc_score is not None:
        components.append({
            "name": "DSA / Competitive Coding",
            "score": round(cc_score, 1),
            "weight": PRODUCT_WEIGHTS["dsa_competitive"],
            "source": "platform_sync",
        })
        available_count += 1
    else:
        components.append({
            "name": "DSA / Competitive Coding",
            "score": None,
            "weight": PRODUCT_WEIGHTS["dsa_competitive"],
            "source": None,
        })

    # 2. Projects
    project_score = _score_projects(projects)
    if project_score is not None:
        components.append({
            "name": "Projects",
            "score": round(project_score, 1),
            "weight": PRODUCT_WEIGHTS["projects"],
            "source": "student_submitted",
        })
        available_count += 1
    else:
        components.append({
            "name": "Projects",
            "score": None,
            "weight": PRODUCT_WEIGHTS["projects"],
            "source": None,
        })

    # 3. Internships
    internship_score = _score_internships(internships)
    if internship_score is not None:
        components.append({
            "name": "Internship Experience",
            "score": round(internship_score, 1),
            "weight": PRODUCT_WEIGHTS["internships"],
            "source": "student_submitted",
        })
        available_count += 1
    else:
        components.append({
            "name": "Internship Experience",
            "score": None,
            "weight": PRODUCT_WEIGHTS["internships"],
            "source": None,
        })

    # 4. CS Fundamentals
    cs_score = _score_cs_fundamentals(skill_assessment)
    if cs_score is not None:
        components.append({
            "name": "CS Fundamentals",
            "score": round(cs_score, 1),
            "weight": PRODUCT_WEIGHTS["cs_fundamentals"],
            "source": "assessment",
        })
        available_count += 1
    else:
        components.append({
            "name": "CS Fundamentals",
            "score": None,
            "weight": PRODUCT_WEIGHTS["cs_fundamentals"],
            "source": None,
        })

    # 5. OA Coding
    if oa_clearance_rate is not None:
        score = min(100.0, oa_clearance_rate * 100)
        components.append({
            "name": "OA Coding Signal",
            "score": round(score, 1),
            "weight": PRODUCT_WEIGHTS["oa_coding"],
            "source": "recruitment_history",
        })
        available_count += 1
    else:
        components.append({
            "name": "OA Coding Signal",
            "score": None,
            "weight": PRODUCT_WEIGHTS["oa_coding"],
            "source": None,
        })

    # 6. GitHub / Open Source Evidence
    gh_score = None
    if github_evidence and github_evidence.get("score") is not None:
        gh_score = github_evidence["score"]
    if gh_score is not None:
        components.append({
            "name": "Engineering Evidence (GitHub)",
            "score": round(gh_score, 1),
            "weight": PRODUCT_WEIGHTS["github_evidence"],
            "source": "platform_sync",
        })
        available_count += 1
    else:
        components.append({
            "name": "Engineering Evidence (GitHub)",
            "score": None,
            "weight": PRODUCT_WEIGHTS["github_evidence"],
            "source": None,
        })

    total_score, _ = _weighted_score(components)
    confidence = _confidence(available_count)

    return {
        "status": "HEURISTIC",
        "score": total_score,
        "confidence": confidence,
        "components": components,
        "label": "Product Readiness Indicator",
    }


def _score_projects(projects: list[dict] | None) -> float | None:
    """Score project portfolio quality."""
    if not projects:
        return None

    count = len(projects)
    if count == 0:
        return None

    # More projects = better, but with diminishing returns (cap at 5)
    count_signal = min(1.0, count / 5)

    # Diversity of project types
    types = {p.get("project_type", "OTHER") for p in projects}
    diversity_signal = min(1.0, len(types) / 3)

    # Projects with live URLs show deployment capability
    deployed = sum(1 for p in projects if p.get("live_url"))
    deployed_signal = min(1.0, deployed / 2)

    # Projects with GitHub show code availability
    has_code = sum(1 for p in projects if p.get("github_url"))
    code_signal = min(1.0, has_code / 3)

    score = (
        count_signal * 30 +
        diversity_signal * 20 +
        deployed_signal * 30 +
        code_signal * 20
    )
    return min(100.0, score)


def _score_internships(internships: list[dict] | None) -> float | None:
    """Score internship experience."""
    if not internships:
        return None

    count = len(internships)
    if count == 0:
        return None

    # Count signal (1 internship is good, 2+ is great)
    count_signal = min(1.0, count / 2)

    # Total duration in months
    total_months = sum(i.get("duration_months") or 0 for i in internships)
    duration_signal = min(1.0, total_months / 6)

    # Tech stack diversity
    all_tech = set()
    for i in internships:
        all_tech.update(i.get("tech_stack") or [])
    tech_signal = min(1.0, len(all_tech) / 4)

    score = (
        count_signal * 40 +
        duration_signal * 35 +
        tech_signal * 25
    )
    return min(100.0, score)


def _score_cs_fundamentals(assessment: dict[str, Any] | None) -> float | None:
    """Score CS fundamentals from skill assessment."""
    if not assessment:
        return None

    fields = ["dsa_score", "dbms_score", "os_score", "cn_score",
              "oop_score", "system_design_score"]
    scores = [assessment[f] for f in fields if assessment.get(f) is not None]
    if not scores:
        return None

    return min(100.0, sum(scores) / len(scores))


def _weighted_score(components: list[dict]) -> tuple[float | None, float]:
    available = [(c["score"], c["weight"]) for c in components if c["score"] is not None]
    if not available:
        return None, 0.0
    total_weight = sum(w for _, w in available)
    if total_weight == 0:
        return None, 0.0
    score = sum(s * w for s, w in available) / total_weight
    return round(score, 1), total_weight


def _confidence(available_count: int) -> str:
    if available_count >= CONFIDENCE_THRESHOLDS["HIGH"]:
        return "HIGH"
    if available_count >= CONFIDENCE_THRESHOLDS["MEDIUM"]:
        return "MEDIUM"
    return "LOW"
