"""Service Track Readiness Indicator.

Evaluates practical readiness for service-sector recruitment:
- Quantitative aptitude and logical reasoning
- Core problem solving and recruitment OA clearance performance
- Core CS fundamentals (DBMS, OS, Networks)
- Academic foundation (light CGPA benchmark)

CRITICAL: Campus eligibility policy is deterministic access and is NEVER double-counted here.
Does NOT pretend to be ML prediction — clearly labeled HEURISTIC.
"""
from typing import Any

from app.services.readiness.config import SERVICE_WEIGHTS, CONFIDENCE_THRESHOLDS, MIN_EVIDENCE_COVERAGE_THRESHOLD


def compute(
    eligibility_pct: float | None,  # Retained in signature for interface compatibility, but not double-counted
    student: dict[str, Any],
    skill_assessment: dict[str, Any] | None,
    oa_clearance_rate: float | None,
) -> dict[str, Any]:
    """Compute service track readiness indicator without double-counting campus eligibility.

    Returns:
        {
            "status": "HEURISTIC" | "PARTIAL" | "UNAVAILABLE",
            "score": 82,
            "confidence": "MEDIUM",
            "evidence_coverage": 65,
            "components": [...],
            "label": "Service Readiness Indicator"
        }
    """
    components = []
    available_count = 0

    # 1. Aptitude & Logical Reasoning (35% weight)
    apt_score = None
    if skill_assessment:
        scores = [s for s in [skill_assessment.get("aptitude_score"), skill_assessment.get("reasoning_score")] if s is not None]
        if scores:
            apt_score = sum(scores) / len(scores)

    if apt_score is not None:
        components.append({
            "name": "Aptitude & Reasoning",
            "score": round(min(100.0, apt_score), 1),
            "weight": SERVICE_WEIGHTS["aptitude_reasoning"],
            "source": "skill_assessment",
        })
        available_count += 1
    else:
        components.append({
            "name": "Aptitude & Reasoning",
            "score": None,
            "weight": SERVICE_WEIGHTS["aptitude_reasoning"],
            "source": None,
        })

    # 2. Problem Solving & OA Clearance (30% weight)
    coding_score = None
    if oa_clearance_rate is not None:
        coding_score = min(100.0, oa_clearance_rate * 100)
    elif skill_assessment and skill_assessment.get("dsa_score") is not None:
        coding_score = skill_assessment["dsa_score"]

    if coding_score is not None:
        components.append({
            "name": "Problem Solving & OA Performance",
            "score": round(coding_score, 1),
            "weight": SERVICE_WEIGHTS["basic_coding_oa"],
            "source": "recruitment_history" if oa_clearance_rate is not None else "skill_assessment",
        })
        available_count += 1
    else:
        components.append({
            "name": "Problem Solving & OA Performance",
            "score": None,
            "weight": SERVICE_WEIGHTS["basic_coding_oa"],
            "source": None,
        })

    # 3. Core CS Basics (20% weight)
    cs_basics = None
    if skill_assessment:
        cs_fields = ["dbms_score", "os_score", "cn_score"]
        cs_scores = [skill_assessment[f] for f in cs_fields if skill_assessment.get(f) is not None]
        if cs_scores:
            cs_basics = sum(cs_scores) / len(cs_scores)

    if cs_basics is not None:
        components.append({
            "name": "Core CS Fundamentals",
            "score": round(min(100.0, cs_basics), 1),
            "weight": SERVICE_WEIGHTS["core_cs_basics"],
            "source": "skill_assessment",
        })
        available_count += 1
    else:
        components.append({
            "name": "Core CS Fundamentals",
            "score": None,
            "weight": SERVICE_WEIGHTS["core_cs_basics"],
            "source": None,
        })

    # 4. Academic Foundation (15% weight — CGPA baseline without double-counting backlogs/10th/12th policy)
    cgpa = student.get("cgpa")
    if cgpa is not None:
        acad_score = min(100.0, cgpa * 10)
        components.append({
            "name": "Academic Foundation (CGPA)",
            "score": round(acad_score, 1),
            "weight": SERVICE_WEIGHTS["academic_foundation"],
            "source": "institutional",
        })
        available_count += 1
    else:
        components.append({
            "name": "Academic Foundation (CGPA)",
            "score": None,
            "weight": SERVICE_WEIGHTS["academic_foundation"],
            "source": None,
        })

    # Compute weighted score and evidence coverage
    total_score, available_weight = _weighted_score(components)
    total_configured_weight = sum(SERVICE_WEIGHTS.values())
    evidence_coverage = round((available_weight / total_configured_weight) * 100) if total_configured_weight else 0.0

    if total_score is None or available_count == 0:
        status = "UNAVAILABLE"
    elif evidence_coverage < MIN_EVIDENCE_COVERAGE_THRESHOLD:
        status = "PARTIAL"
    else:
        status = "HEURISTIC"

    confidence = _confidence(available_count)

    return {
        "status": status,
        "score": total_score,
        "confidence": confidence,
        "evidence_coverage": evidence_coverage,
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
