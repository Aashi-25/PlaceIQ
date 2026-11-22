"""
interview_readiness.py — Technical Interview Readiness Index for PlaceIQ Gate 3.

Design philosophy (Option A + C):
  - Option A: Uses features the OA model ignores entirely — project evidence,
    internship depth, tech stack breadth, GitHub activity — in addition to skill scores.
  - Option C: Transparent weighted index (not a black-box probability). Every
    factor is explainable, auditable, and directly actionable.

What this measures:
  "How well-prepared is a student for the factors within their control
   during a technical interview?"

What this explicitly does NOT measure:
  - Communication fluency (unobservable from DB data)
  - Interviewer subjectivity / cultural fit
  - Interview-day nervousness or luck
  - Company-specific bar variance

Output:
  score: 0–100 weighted index
  band: STRONG / HIGH / MODERATE / LOW
  layer_breakdown: how each of the 3 layers contributed
  factor_contributions: SHAP-style per-factor delta from baseline (50)
  gaps: factors below target, sorted by impact (actionable)
  recommendations: specific, non-generic advice per gap
  interpretation: plain-English summary
"""
from __future__ import annotations

import logging
from datetime import date, datetime, timezone
from typing import Any

logger = logging.getLogger(__name__)

# ─── Weights (sum to 1.0) ─────────────────────────────────────────────────────
# These reflect what interviewers at product and service companies actually probe.
# They are domain-knowledge weights, NOT learned ML coefficients.
# Documented rationale for each is below.

# Layer 1 — Skill Depth (40%)
# "Can you answer technical questions on core CS topics?"
# System Design and OOP weighted more than OA model because interviewers
# specifically probe these in depth (not just pattern-matching like in OA).
SKILL_WEIGHTS = {
    "dsa_score":           0.30,  # Most universally asked; LeetCode-style
    "system_design_score": 0.25,  # Product companies probe heavily; OA model ignores this
    "oop_score":           0.20,  # Design patterns, SOLID — common deep-dive topic
    "dbms_score":          0.12,  # DB design, normalization, indexes — often asked
    "os_score":            0.08,  # Processes, threading, memory — SDE roles
    "cn_score":            0.05,  # Networking — backend/infra roles
}
SKILL_LAYER_WEIGHT = 0.40

# Layer 2 — Evidence Depth (35%)
# "Have you built anything real, beyond textbook exercises?"
# OA model uses zero project/internship data. This is the key differentiator.
# Interviewers almost always ask "walk me through a project" or "what did you
# build in your internship?" — this layer directly captures that dimension.
EVIDENCE_LAYER_WEIGHT = 0.35
# Sub-weights within evidence layer (sum to 1.0):
EVIDENCE_SUB_WEIGHTS = {
    "project_depth":        0.50,  # Verified projects × complexity — depth matters most
    "tech_breadth":         0.25,  # Unique tech categories used — breadth of knowledge
    "internship_signal":    0.25,  # Real-world experience; verified weighted more
}

# Layer 3 — Engineering Activity (25%)
# "Are you an active, practicing engineer or just a student who scored well?"
# OA model uses no GitHub/activity data. Interviewers notice active coders.
ACTIVITY_LAYER_WEIGHT = 0.25
ACTIVITY_SUB_WEIGHTS = {
    "github_recency":       0.60,  # Days since last push — active builder signal
    "competitive_coding":   0.40,  # LeetCode/Codeforces activity proxy
}

# ─── Score → Band mapping ─────────────────────────────────────────────────────
BANDS = [
    (80, "STRONG",   "Interview-ready. Push for placement actively."),
    (65, "HIGH",     "Minor preparation gaps. Ready in 2–3 focused weeks."),
    (50, "MODERATE", "Structured preparation needed across 4–6 weeks."),
    (0,  "LOW",      "Foundational gaps. Targeted TPC intervention required."),
]

# Target scores per factor (what a well-prepared student looks like)
FACTOR_TARGETS = {
    "dsa_score":           72,
    "system_design_score": 65,
    "oop_score":           68,
    "dbms_score":          65,
    "os_score":            60,
    "cn_score":            55,
    "project_depth":       70,
    "tech_breadth":        65,
    "internship_signal":   60,
    "github_recency":      70,
    "competitive_coding":  60,
}

# Project verification multipliers — same as evidence_scoring.py for consistency
VERIFICATION_MULTIPLIERS = {
    "TPC_VERIFIED":  1.0,
    "AUTO_VERIFIED": 0.8,
    "UNVERIFIED":    0.4,
    "REJECTED":      0.0,
}

# Tech categories for breadth scoring
TECH_CATEGORIES = {
    "frontend":   {"react", "vue", "angular", "svelte", "nextjs", "next", "html", "css", "tailwind"},
    "backend":    {"fastapi", "express", "django", "flask", "spring", "nestjs", "node", "nodejs", "go", "rails"},
    "database":   {"postgresql", "postgres", "mysql", "mongodb", "sqlite", "redis", "supabase", "firebase", "prisma"},
    "devops":     {"docker", "kubernetes", "aws", "gcp", "azure", "github actions", "ci/cd", "nginx", "vercel"},
    "ai_ml":      {"pytorch", "tensorflow", "sklearn", "scikit", "huggingface", "openai", "langchain", "pandas", "numpy"},
    "mobile":     {"react native", "flutter", "android", "ios", "kotlin", "swift", "dart"},
    "auth":       {"jwt", "oauth", "auth0", "supabase auth", "passport", "bcrypt"},
    "testing":    {"jest", "pytest", "cypress", "mocha", "vitest", "unittest"},
}


# ─── Main entry point ─────────────────────────────────────────────────────────

def compute_interview_readiness(
    skill_assessment: dict[str, Any] | None,
    projects: list[dict[str, Any]],
    internships: list[dict[str, Any]],
    dev_profile: dict[str, Any] | None,
    cohort_percentiles: dict[str, float] | None = None,
) -> dict[str, Any]:
    """
    Compute the Technical Interview Readiness Index.

    Args:
        skill_assessment: dict with dsa_score, system_design_score, etc. (can be None)
        projects: list of project dicts with verification_status, complexity_score, tech_stack
        internships: list of internship dicts with verification_status, duration_months, tech_stack
        dev_profile: dict with github_contributions_signal, leetcode_total_solved, etc.
        cohort_percentiles: optional dict of factor → cohort average for relative comparison

    Returns:
        Full readiness report dict.
    """
    # ── Layer 1: Skill Depth ──────────────────────────────────────────────────
    skill_scores = _compute_skill_scores(skill_assessment)
    skill_layer_raw = _weighted_avg(skill_scores, SKILL_WEIGHTS)   # 0–100
    skill_layer_contribution = skill_layer_raw * SKILL_LAYER_WEIGHT

    # ── Layer 2: Evidence Depth ───────────────────────────────────────────────
    project_depth_score  = _compute_project_depth(projects)        # 0–100
    tech_breadth_score   = _compute_tech_breadth(projects, internships)  # 0–100
    internship_score     = _compute_internship_signal(internships)  # 0–100

    evidence_scores = {
        "project_depth":     project_depth_score,
        "tech_breadth":      tech_breadth_score,
        "internship_signal": internship_score,
    }
    evidence_layer_raw = _weighted_avg(evidence_scores, EVIDENCE_SUB_WEIGHTS)
    evidence_layer_contribution = evidence_layer_raw * EVIDENCE_LAYER_WEIGHT

    # ── Layer 3: Engineering Activity ─────────────────────────────────────────
    github_recency_score    = _compute_github_recency(dev_profile)   # 0–100
    competitive_coding_score = _compute_competitive_coding(dev_profile)  # 0–100

    activity_scores = {
        "github_recency":    github_recency_score,
        "competitive_coding": competitive_coding_score,
    }
    activity_layer_raw = _weighted_avg(activity_scores, ACTIVITY_SUB_WEIGHTS)
    activity_layer_contribution = activity_layer_raw * ACTIVITY_LAYER_WEIGHT

    # ── Aggregate index ───────────────────────────────────────────────────────
    total_score = round(
        skill_layer_contribution + evidence_layer_contribution + activity_layer_contribution,
        1
    )
    band, band_message = _get_band(total_score)

    # ── All factor scores (flat) for gap analysis ─────────────────────────────
    all_factors = {**skill_scores, **evidence_scores, **activity_scores}

    # ── SHAP-style factor contributions (delta from 50 baseline) ──────────────
    # For each factor: contribution = (actual_score - 50) × effective_weight
    # Positive = helps the student, Negative = drags the score down
    factor_contributions = _compute_factor_contributions(
        skill_scores, evidence_scores, activity_scores
    )

    # ── Gap analysis ──────────────────────────────────────────────────────────
    gaps = _compute_gaps(all_factors, factor_contributions)

    # ── Recommendations ───────────────────────────────────────────────────────
    recommendations = _generate_recommendations(gaps, band)

    # ── Interpretation ────────────────────────────────────────────────────────
    interpretation = _generate_interpretation(total_score, band, gaps, skill_scores, evidence_scores)

    # ── Data coverage ─────────────────────────────────────────────────────────
    has_skills     = skill_assessment is not None
    has_projects   = len(projects) > 0
    has_internship = len(internships) > 0
    has_github     = dev_profile is not None and (
        dev_profile.get("github_contributions_signal") is not None or
        dev_profile.get("github_username")
    )
    coverage_pct = sum([has_skills, has_projects, has_internship, has_github]) * 25

    return {
        "score":        total_score,
        "band":         band,
        "band_message": band_message,
        "coverage_pct": coverage_pct,
        "layer_breakdown": {
            "skill_depth": {
                "label":        "Skill Depth (CS Knowledge)",
                "weight_pct":   40,
                "raw_score":    round(skill_layer_raw, 1),
                "contribution": round(skill_layer_contribution, 1),
                "factors":      {k: round(v, 1) for k, v in skill_scores.items()},
                "data_present": has_skills,
            },
            "evidence_depth": {
                "label":        "Evidence Depth (What You've Built)",
                "weight_pct":   35,
                "raw_score":    round(evidence_layer_raw, 1),
                "contribution": round(evidence_layer_contribution, 1),
                "factors":      {k: round(v, 1) for k, v in evidence_scores.items()},
                "data_present": has_projects or has_internship,
            },
            "engineering_activity": {
                "label":        "Engineering Activity (Are You an Active Builder?)",
                "weight_pct":   25,
                "raw_score":    round(activity_layer_raw, 1),
                "contribution": round(activity_layer_contribution, 1),
                "factors":      {k: round(v, 1) for k, v in activity_scores.items()},
                "data_present": has_github,
            },
        },
        "factor_contributions": factor_contributions,
        "gaps":            gaps[:5],   # top 5 gaps
        "recommendations": recommendations[:4],  # top 4 recommendations
        "interpretation":  interpretation,
        "disclaimer": (
            "This index measures technical preparation factors within your control. "
            "It does not predict interview outcomes, which also depend on communication, "
            "interviewer judgment, and contextual factors this system cannot observe."
        ),
    }


# ─── Layer 1: Skill scores ────────────────────────────────────────────────────

def _compute_skill_scores(assessment: dict | None) -> dict[str, float]:
    """Return skill scores 0–100; default to 0 if assessment missing."""
    if not assessment:
        return {k: 0.0 for k in SKILL_WEIGHTS}
    return {
        "dsa_score":           float(assessment.get("dsa_score") or 0),
        "system_design_score": float(assessment.get("system_design_score") or 0),
        "oop_score":           float(assessment.get("oop_score") or 0),
        "dbms_score":          float(assessment.get("dbms_score") or 0),
        "os_score":            float(assessment.get("os_score") or 0),
        "cn_score":            float(assessment.get("cn_score") or 0),
    }


# ─── Layer 2: Evidence scores ─────────────────────────────────────────────────

def _compute_project_depth(projects: list[dict]) -> float:
    """
    Score 0–100 based on verified project depth.
    Formula: sum(complexity × verification_multiplier) normalized, capped at 3 projects.
    Deep verified projects score higher than many shallow unverified ones.
    """
    if not projects:
        return 0.0

    scored = []
    for p in projects:
        status = p.get("verification_status", "UNVERIFIED")
        multiplier = VERIFICATION_MULTIPLIERS.get(status, 0.4)
        complexity = float(p.get("complexity_score") or 40.0)  # default mid-complexity
        scored.append(min(100.0, complexity) * multiplier)

    # Take top 3 projects (interviewers typically ask about 2–3)
    scored.sort(reverse=True)
    top3 = scored[:3]

    # Weighted: best project counts most (60%), second (30%), third (10%)
    weights = [0.60, 0.30, 0.10]
    total = sum(s * w for s, w in zip(top3, weights))
    return round(min(100.0, total), 1)


def _compute_tech_breadth(projects: list[dict], internships: list[dict]) -> float:
    """
    Score 0–100 based on unique technology categories used across all work.
    Breadth demonstrates that the student can discuss different architectural
    layers (frontend, backend, database, devops, ML) — interviewers probe this.
    Max score at 5+ distinct categories.
    """
    all_tech: set[str] = set()

    for item in list(projects) + list(internships):
        stack = item.get("tech_stack") or []
        if isinstance(stack, list):
            for tech in stack:
                if tech:
                    all_tech.add(str(tech).lower().strip())

    if not all_tech:
        return 0.0

    matched_categories: set[str] = set()
    for tech in all_tech:
        for category, keywords in TECH_CATEGORIES.items():
            if any(kw in tech for kw in keywords):
                matched_categories.add(category)
                break

    # 5+ categories = full score; linear scale below
    score = min(100.0, (len(matched_categories) / 5.0) * 100.0)
    return round(score, 1)


def _compute_internship_signal(internships: list[dict]) -> float:
    """
    Score 0–100 based on internship experience.
    Verification status and duration both matter.
    Interviewers ask "what did you do in your internship" — verified ones have more credibility.
    """
    if not internships:
        return 0.0

    best = 0.0
    for internship in internships:
        status = internship.get("verification_status", "UNVERIFIED")
        multiplier = {"VERIFIED": 1.0, "UNVERIFIED": 0.5, "REJECTED": 0.0}.get(status, 0.5)
        duration = float(internship.get("duration_months") or 1.0)

        # Duration scoring: 1 month = 40, 2 months = 65, 3+ months = 85, 6+ months = 100
        if duration >= 6:
            dur_score = 100.0
        elif duration >= 3:
            dur_score = 85.0
        elif duration >= 2:
            dur_score = 65.0
        else:
            dur_score = 40.0

        score = dur_score * multiplier
        best = max(best, score)

    return round(min(100.0, best), 1)


# ─── Layer 3: Activity scores ─────────────────────────────────────────────────

def _compute_github_recency(dev_profile: dict | None) -> float:
    """
    Score 0–100 based on recency of GitHub activity.
    Recent pushes signal an active, practicing engineer.
    days_since_push is computed from github_contributions_signal or last_push_date.
    """
    if not dev_profile:
        return 0.0

    # Try contribution signal (normalized 0–100 by platform sync service)
    contrib = dev_profile.get("github_contributions_signal")
    if contrib is not None:
        return round(min(100.0, float(contrib)), 1)

    # Fallback: check if GitHub username exists at all (20 pts for having account)
    if dev_profile.get("github_username"):
        return 20.0

    return 0.0


def _compute_competitive_coding(dev_profile: dict | None) -> float:
    """
    Score 0–100 based on LeetCode + Codeforces activity.
    Proxy for active DSA practice — different from the DSA assessment score
    (which is a test result). This measures ongoing practice habits.
    """
    if not dev_profile:
        return 0.0

    score = 0.0

    # LeetCode: solved count → score
    lc_solved = int(dev_profile.get("leetcode_total_solved") or 0)
    if lc_solved >= 400:
        lc_score = 100.0
    elif lc_solved >= 200:
        lc_score = 80.0
    elif lc_solved >= 100:
        lc_score = 60.0
    elif lc_solved >= 50:
        lc_score = 40.0
    elif lc_solved > 0:
        lc_score = 20.0
    else:
        lc_score = 0.0

    # Codeforces: rating → score
    cf_rating = int(dev_profile.get("codeforces_rating") or 0)
    if cf_rating >= 1600:
        cf_score = 100.0
    elif cf_rating >= 1200:
        cf_score = 70.0
    elif cf_rating >= 800:
        cf_score = 40.0
    elif cf_rating > 0:
        cf_score = 20.0
    else:
        cf_score = 0.0

    # LeetCode contest rating bonus
    lc_contest = float(dev_profile.get("leetcode_contest_rating") or 0)
    contest_bonus = min(20.0, (lc_contest - 1500) / 10) if lc_contest > 1500 else 0.0

    # Combined: LeetCode 60% + Codeforces 40% + contest bonus capped
    score = (lc_score * 0.60) + (cf_score * 0.40) + contest_bonus
    return round(min(100.0, score), 1)


# ─── Utility helpers ──────────────────────────────────────────────────────────

def _weighted_avg(scores: dict[str, float], weights: dict[str, float]) -> float:
    """Compute weighted average. Handles missing keys gracefully."""
    total_weight = 0.0
    weighted_sum = 0.0
    for key, weight in weights.items():
        val = scores.get(key, 0.0)
        weighted_sum += val * weight
        total_weight += weight
    if total_weight == 0:
        return 0.0
    return round(weighted_sum / total_weight, 1)


def _get_band(score: float) -> tuple[str, str]:
    for threshold, band, message in BANDS:
        if score >= threshold:
            return band, message
    return "LOW", BANDS[-1][2]


def _compute_factor_contributions(
    skill_scores: dict,
    evidence_scores: dict,
    activity_scores: dict,
) -> list[dict]:
    """
    SHAP-style: for each factor, compute how much it moves the score
    above or below the neutral baseline (50).
    contribution = (score - 50) × effective_weight_in_total_index
    """
    result = []

    # Effective weights in the total index
    for key, skill_weight in SKILL_WEIGHTS.items():
        effective_weight = SKILL_LAYER_WEIGHT * skill_weight
        raw = skill_scores.get(key, 0.0)
        contribution = round((raw - 50) * effective_weight, 2)
        result.append({
            "factor": key,
            "label": _factor_label(key),
            "score": round(raw, 1),
            "target": FACTOR_TARGETS.get(key, 65),
            "contribution": contribution,
            "layer": "skill_depth",
        })

    for key, sub_weight in EVIDENCE_SUB_WEIGHTS.items():
        effective_weight = EVIDENCE_LAYER_WEIGHT * sub_weight
        raw = evidence_scores.get(key, 0.0)
        contribution = round((raw - 50) * effective_weight, 2)
        result.append({
            "factor": key,
            "label": _factor_label(key),
            "score": round(raw, 1),
            "target": FACTOR_TARGETS.get(key, 65),
            "contribution": contribution,
            "layer": "evidence_depth",
        })

    for key, sub_weight in ACTIVITY_SUB_WEIGHTS.items():
        effective_weight = ACTIVITY_LAYER_WEIGHT * sub_weight
        raw = activity_scores.get(key, 0.0)
        contribution = round((raw - 50) * effective_weight, 2)
        result.append({
            "factor": key,
            "label": _factor_label(key),
            "score": round(raw, 1),
            "target": FACTOR_TARGETS.get(key, 65),
            "contribution": contribution,
            "layer": "engineering_activity",
        })

    # Sort: most negative (biggest drags) first
    result.sort(key=lambda x: x["contribution"])
    return result


def _compute_gaps(
    all_factors: dict[str, float],
    factor_contributions: list[dict],
) -> list[dict]:
    """
    Return factors where current score < target, sorted by impact (gap × effective weight).
    These are the actionable improvement areas.
    """
    gaps = []
    for fc in factor_contributions:
        current = fc["score"]
        target = fc["target"]
        if current < target:
            gap_size = target - current
            gaps.append({
                "factor":       fc["factor"],
                "label":        fc["label"],
                "current":      current,
                "target":       target,
                "gap":          round(gap_size, 1),
                "contribution": fc["contribution"],
                "layer":        fc["layer"],
            })
    gaps.sort(key=lambda x: x["contribution"])  # most negative first
    return gaps


def _generate_recommendations(gaps: list[dict], band: str) -> list[dict]:
    """Generate specific, actionable recommendations for the top gaps."""
    advice_map = {
        "dsa_score": {
            "action": "DSA Practice",
            "detail": "Solve 3 LeetCode medium problems daily. Focus on Trees, Graphs, and DP — the top 3 interview topics.",
            "resource": "NeetCode 150 roadmap",
            "timeline": "4–6 weeks",
        },
        "system_design_score": {
            "action": "System Design Study",
            "detail": "Study Designing Data-Intensive Applications. Practice designing URL shortener, chat app, and feed system.",
            "resource": "Alex Xu's System Design Interview book",
            "timeline": "3–5 weeks",
        },
        "oop_score": {
            "action": "OOP & Design Patterns",
            "detail": "Implement the 5 most common design patterns (Factory, Singleton, Observer, Strategy, Decorator) with examples.",
            "resource": "Refactoring.guru patterns",
            "timeline": "2–3 weeks",
        },
        "dbms_score": {
            "action": "Database Fundamentals",
            "detail": "Revise normalization (1NF–BCNF), indexing strategies, transactions, and practice complex SQL queries.",
            "resource": "GATE DBMS notes + LeetCode SQL 50",
            "timeline": "2–3 weeks",
        },
        "os_score": {
            "action": "Operating Systems Review",
            "detail": "Focus on process scheduling, deadlocks, memory management, and virtual memory — common interview topics.",
            "resource": "OSTEP (Operating Systems: Three Easy Pieces)",
            "timeline": "2 weeks",
        },
        "cn_score": {
            "action": "Computer Networks",
            "detail": "Revise TCP/IP stack, HTTP/HTTPS, DNS, load balancers. These appear in backend and system design rounds.",
            "resource": "Kurose & Ross textbook chapters 1–4",
            "timeline": "1–2 weeks",
        },
        "project_depth": {
            "action": "Build a Deep Project",
            "detail": "Build one production-quality project end-to-end: backend API + DB + auth + deployment. Get it TPC-verified.",
            "resource": "Pick a real problem from your domain",
            "timeline": "4–6 weeks",
        },
        "tech_breadth": {
            "action": "Expand Tech Stack",
            "detail": "Add Docker, a cloud service, or a testing framework to your next project. Interviewers ask about deployment.",
            "resource": "Docker Getting Started tutorial",
            "timeline": "1–2 weeks",
        },
        "internship_signal": {
            "action": "Seek Internship / Research Project",
            "detail": "Apply for summer internships or join a faculty research project. Real-world context is a strong interview signal.",
            "resource": "Internshala, LinkedIn, college placement portal",
            "timeline": "Apply now for next cycle",
        },
        "github_recency": {
            "action": "Build in Public",
            "detail": "Make at least 5 commits per week to a public GitHub project. Interviewers check GitHub profiles.",
            "resource": "Pin your 3 best repos with good READMEs",
            "timeline": "Start today",
        },
        "competitive_coding": {
            "action": "Competitive Coding Practice",
            "detail": "Participate in weekly LeetCode or Codeforces contests. Even 1–2 per month improves speed and confidence.",
            "resource": "LeetCode Weekly Contest (every Sunday)",
            "timeline": "Ongoing",
        },
    }

    recommendations = []
    for gap in gaps[:4]:
        factor = gap["factor"]
        if factor in advice_map:
            rec = advice_map[factor].copy()
            rec["factor"] = factor
            rec["current_score"] = gap["current"]
            rec["target_score"] = gap["target"]
            recommendations.append(rec)

    return recommendations


def _generate_interpretation(
    score: float,
    band: str,
    gaps: list[dict],
    skill_scores: dict,
    evidence_scores: dict,
) -> str:
    """Generate a plain-English summary of the student's interview readiness."""
    top_gap = gaps[0]["label"] if gaps else None
    project_depth = evidence_scores.get("project_depth", 0)
    has_evidence = project_depth > 30

    band_texts = {
        "STRONG": "Your technical preparation is strong across skill knowledge, project evidence, and coding activity.",
        "HIGH": "Your preparation is good but has targeted gaps that could surface in interviews.",
        "MODERATE": "Your preparation needs structured effort across multiple dimensions before interview readiness.",
        "LOW": "Foundational preparation is needed. Focus on building skills and evidence before targeting placements.",
    }

    text = band_texts.get(band, "")
    if top_gap:
        text += f" Your biggest improvement opportunity is {top_gap}."
    if not has_evidence and band != "STRONG":
        text += " Building a verified, complex project would significantly strengthen your profile."

    return text


def _factor_label(key: str) -> str:
    labels = {
        "dsa_score":           "DSA & Algorithms",
        "system_design_score": "System Design",
        "oop_score":           "OOP & Design Patterns",
        "dbms_score":          "Database & SQL",
        "os_score":            "Operating Systems",
        "cn_score":            "Computer Networks",
        "project_depth":       "Project Depth & Complexity",
        "tech_breadth":        "Technology Stack Breadth",
        "internship_signal":   "Internship Experience",
        "github_recency":      "GitHub / Coding Activity",
        "competitive_coding":  "Competitive Programming",
    }
    return labels.get(key, key.replace("_", " ").title())
