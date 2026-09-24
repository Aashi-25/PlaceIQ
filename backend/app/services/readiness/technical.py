"""Technical Readiness — separate from campus eligibility.

A student can have:
    Campus Eligibility: LOW
    Technical Readiness: HIGH

Technical readiness does NOT use 10th/12th marks as capability indicators.
"""
from typing import Any

from app.services.readiness.config import TECHNICAL_WEIGHTS, CONFIDENCE_THRESHOLDS


def compute(
    competitive_coding: dict[str, Any] | None,
    github_evidence: dict[str, Any] | None,
    projects: list[dict] | None,
    internships: list[dict] | None,
    skill_assessment: dict[str, Any] | None,
) -> dict[str, Any]:
    """Compute technical readiness indicator.

    Explicitly excludes campus eligibility, 10th/12th marks, CGPA.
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
            "weight": TECHNICAL_WEIGHTS["dsa_competitive"],
            "source": "platform_sync",
        })
        available_count += 1
    else:
        components.append({
            "name": "DSA / Competitive Coding",
            "score": None,
            "weight": TECHNICAL_WEIGHTS["dsa_competitive"],
            "source": None,
        })

    # 2. Projects
    project_score = _score_projects(projects)
    if project_score is not None:
        components.append({
            "name": "Projects",
            "score": round(project_score, 1),
            "weight": TECHNICAL_WEIGHTS["projects"],
            "source": "student_submitted",
        })
        available_count += 1
    else:
        components.append({
            "name": "Projects",
            "score": None,
            "weight": TECHNICAL_WEIGHTS["projects"],
            "source": None,
        })

    # 3. Internships
    internship_score = _score_internships(internships)
    if internship_score is not None:
        components.append({
            "name": "Internships",
            "score": round(internship_score, 1),
            "weight": TECHNICAL_WEIGHTS["internships"],
            "source": "student_submitted",
        })
        available_count += 1
    else:
        components.append({
            "name": "Internships",
            "score": None,
            "weight": TECHNICAL_WEIGHTS["internships"],
            "source": None,
        })

    # 4. CS Fundamentals
    cs_score = _score_cs_fundamentals(skill_assessment)
    if cs_score is not None:
        components.append({
            "name": "CS Fundamentals",
            "score": round(cs_score, 1),
            "weight": TECHNICAL_WEIGHTS["cs_fundamentals"],
            "source": "assessment",
        })
        available_count += 1
    else:
        components.append({
            "name": "CS Fundamentals",
            "score": None,
            "weight": TECHNICAL_WEIGHTS["cs_fundamentals"],
            "source": None,
        })

    # 5. GitHub Evidence
    gh_score = None
    if github_evidence and github_evidence.get("score") is not None:
        gh_score = github_evidence["score"]
    if gh_score is not None:
        components.append({
            "name": "Engineering Evidence (GitHub)",
            "score": round(gh_score, 1),
            "weight": TECHNICAL_WEIGHTS["github_evidence"],
            "source": "platform_sync",
        })
        available_count += 1
    else:
        components.append({
            "name": "Engineering Evidence (GitHub)",
            "score": None,
            "weight": TECHNICAL_WEIGHTS["github_evidence"],
            "source": None,
        })

    total_score, _ = _weighted_score(components)
    confidence = _confidence(available_count)

    return {
        "status": "HEURISTIC",
        "score": total_score,
        "confidence": confidence,
        "components": components,
        "label": "Technical Readiness Indicator",
    }


# Reuse scoring helpers from product track
def _score_projects(projects):
    if not projects:
        return None
    count = len(projects)
    if count == 0:
        return None
    count_signal = min(1.0, count / 5)
    types = {p.get("project_type", "OTHER") for p in projects}
    diversity_signal = min(1.0, len(types) / 3)
    deployed = sum(1 for p in projects if p.get("live_url"))
    deployed_signal = min(1.0, deployed / 2)
    has_code = sum(1 for p in projects if p.get("github_url"))
    code_signal = min(1.0, has_code / 3)
    return min(100.0, count_signal * 30 + diversity_signal * 20 + deployed_signal * 30 + code_signal * 20)


def _score_internships(internships):
    if not internships:
        return None
    count = len(internships)
    if count == 0:
        return None
    count_signal = min(1.0, count / 2)
    total_months = sum(i.get("duration_months") or 0 for i in internships)
    duration_signal = min(1.0, total_months / 6)
    all_tech = set()
    for i in internships:
        all_tech.update(i.get("tech_stack") or [])
    tech_signal = min(1.0, len(all_tech) / 4)
    return min(100.0, count_signal * 40 + duration_signal * 35 + tech_signal * 25)


def _score_cs_fundamentals(assessment):
    if not assessment:
        return None
    fields = ["dsa_score", "dbms_score", "os_score", "cn_score", "oop_score", "system_design_score"]
    scores = [assessment[f] for f in fields if assessment.get(f) is not None]
    if not scores:
        return None
    return min(100.0, sum(scores) / len(scores))


def _weighted_score(components):
    available = [(c["score"], c["weight"]) for c in components if c["score"] is not None]
    if not available:
        return None, 0.0
    total_weight = sum(w for _, w in available)
    if total_weight == 0:
        return None, 0.0
    return round(sum(s * w for s, w in available) / total_weight, 1), total_weight


def _confidence(available_count):
    if available_count >= CONFIDENCE_THRESHOLDS["HIGH"]:
        return "HIGH"
    if available_count >= CONFIDENCE_THRESHOLDS["MEDIUM"]:
        return "MEDIUM"
    return "LOW"
