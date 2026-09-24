"""Centralized heuristic weights for readiness engines.

All magic numbers live here so they can be tuned in one place.
When ML models replace heuristics, this config can be replaced
with model-derived importance scores.

NOTE: These are heuristic weights, NOT learned feature importances.
They represent educated estimates of component relevance. Do not
present them as empirically validated model coefficients.
"""

# ── Service Track Weights ─────────────────────────────────
# Service readiness considers eligibility, academic consistency, aptitude.
SERVICE_WEIGHTS = {
    "campus_eligibility": 0.30,   # Deterministic eligibility percentage
    "cgpa": 0.20,                 # Academic standing
    "backlogs": 0.15,             # Active backlog penalty
    "aptitude": 0.15,             # Aptitude/reasoning score
    "basic_coding": 0.10,         # Basic coding ability (OA history)
    "academic_consistency": 0.10, # 10th/12th marks consistency
}

# ── Product Track Weights ─────────────────────────────────
# Product readiness focuses on technical depth and engineering evidence.
PRODUCT_WEIGHTS = {
    "dsa_competitive": 0.25,      # DSA + competitive coding signal
    "projects": 0.25,             # Project depth and quality
    "internships": 0.15,          # Internship experience
    "cs_fundamentals": 0.15,      # Core CS subject knowledge
    "oa_coding": 0.10,            # Historical OA coding performance
    "github_evidence": 0.10,      # Open source / engineering evidence
}

# ── Technical Readiness Weights ───────────────────────────
# Technical readiness is separate from campus eligibility.
# Does NOT use 10th/12th marks as technical capability indicators.
TECHNICAL_WEIGHTS = {
    "dsa_competitive": 0.30,      # DSA + competitive coding
    "projects": 0.25,             # Project complexity and depth
    "internships": 0.15,          # Real-world experience
    "cs_fundamentals": 0.20,      # Core CS subjects
    "github_evidence": 0.10,      # Engineering practice evidence
}

# ── Score thresholds ──────────────────────────────────────
CONFIDENCE_THRESHOLDS = {
    "HIGH": 4,    # At least 4 components have data
    "MEDIUM": 2,  # 2-3 components have data
    "LOW": 0,     # 0-1 components have data
}

# ── Component caps ────────────────────────────────────────
# Prevents any single component from dominating
MAX_COMPONENT_SCORE = 100.0
MIN_COMPONENT_SCORE = 0.0
