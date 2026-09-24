"""Service Track Readiness Indicator.

Considers campus eligibility, academic standing, aptitude, basic coding.
Does NOT pretend to be ML prediction — clearly labeled HEURISTIC.
"""
from typing import Any

from app.services.readiness.config import SERVICE_WEIGHTS, CONFIDENCE_THRESHOLDS


def compute(
    eligibility_pct: float | None,
    student: dict[str, Any],
    skill_assessment: dict[str, Any] | None,
    oa_clearance_rate: float | None,
) -> dict[str, Any]:
    """Compute service track readiness indicator.

    Returns:
        {
            "status": "HEURISTIC",
            "score": 82,
            "confidence": "MEDIUM",
            "components": [...],
            "label": "Service Readiness Indicator"
        }
    """
    components = []
    available_count = 0

    # 1. Campus eligibility
    if eligibility_pct is not None:
        score = min(100.0, eligibility_pct)
        components.append({
            "name": "Campus Eligibility",
            "score": round(score, 1),
            "weight": SERVICE_WEIGHTS["campus_eligibility"],
            "source": "deterministic_policy",
        })
        available_count += 1
    else:
        components.append({
            "name": "Campus Eligibility",
            "score": None,
            "weight": SERVICE_WEIGHTS["campus_eligibility"],
            "source": None,
        })

    # 2. CGPA
    cgpa = student.get("cgpa")
    if cgpa is not None:
        # Normalize CGPA (0-10 scale) to 0-100
        score = min(100.0, cgpa * 10)
        components.append({
            "name": "Academic Standing (CGPA)",
            "score": round(score, 1),
            "weight": SERVICE_WEIGHTS["cgpa"],
            "source": "institutional",
        })
        available_count += 1
    else:
        components.append({
            "name": "Academic Standing (CGPA)",
            "score": None,
            "weight": SERVICE_WEIGHTS["cgpa"],
            "source": None,
        })

    # 3. Backlogs penalty
    backlogs = student.get("active_backlogs")
    if backlogs is not None:
        # 0 backlogs = 100, each backlog reduces by 25
        score = max(0.0, 100.0 - backlogs * 25)
        components.append({
            "name": "Backlog Status",
            "score": round(score, 1),
            "weight": SERVICE_WEIGHTS["backlogs"],
            "source": "institutional",
        })
        available_count += 1
    else:
        components.append({
            "name": "Backlog Status",
            "score": None,
            "weight": SERVICE_WEIGHTS["backlogs"],
            "source": None,
        })

    # 4. Aptitude
    apt_score = None
    if skill_assessment:
        apt = skill_assessment.get("aptitude_score")
        reasoning = skill_assessment.get("reasoning_score")
        if apt is not None or reasoning is not None:
            scores = [s for s in [apt, reasoning] if s is not None]
            apt_score = sum(scores) / len(scores)

    if apt_score is not None:
        components.append({
            "name": "Aptitude",
            "score": round(min(100.0, apt_score), 1),
            "weight": SERVICE_WEIGHTS["aptitude"],
            "source": "assessment",
        })
        available_count += 1
    else:
        components.append({
            "name": "Aptitude",
            "score": None,
            "weight": SERVICE_WEIGHTS["aptitude"],
            "source": None,
        })

    # 5. Basic coding (OA clearance rate)
    if oa_clearance_rate is not None:
        score = min(100.0, oa_clearance_rate * 100)
        components.append({
            "name": "OA Coding Performance",
            "score": round(score, 1),
            "weight": SERVICE_WEIGHTS["basic_coding"],
            "source": "recruitment_history",
        })
        available_count += 1
    else:
        components.append({
            "name": "OA Coding Performance",
            "score": None,
            "weight": SERVICE_WEIGHTS["basic_coding"],
            "source": None,
        })

    # 6. Academic consistency (10th + 12th)
    m10 = student.get("marks_10")
    m12 = student.get("marks_12")
    if m10 is not None or m12 is not None:
        marks = [m for m in [m10, m12] if m is not None]
        score = sum(marks) / len(marks)
        components.append({
            "name": "Academic Consistency",
            "score": round(min(100.0, score), 1),
            "weight": SERVICE_WEIGHTS["academic_consistency"],
            "source": "institutional",
        })
        available_count += 1
    else:
        components.append({
            "name": "Academic Consistency",
            "score": None,
            "weight": SERVICE_WEIGHTS["academic_consistency"],
            "source": None,
        })

    # Compute weighted score using only available components
    total_score, total_weight = _weighted_score(components)
    confidence = _confidence(available_count)

    return {
        "status": "HEURISTIC",
        "score": total_score,
        "confidence": confidence,
        "components": components,
        "label": "Service Readiness Indicator",
    }


def _weighted_score(components: list[dict]) -> tuple[float | None, float]:
    """Compute weighted average using only components with scores."""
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
