"""
counterfactual_engine.py — Constrained Counterfactual Recommendation Engine

Generates realistic, actionable suggestions for students to improve OA clearance readiness.
Enforces:
- Strict division between immutable (10th, 12th, past OAs, branch) and actionable (aptitude, DSA, reasoning, backlogs) features.
- Never invents baseline scores for missing assessments (requires diagnostic assessment first).
- Realistic, bounded increment steps (+5, +10, +15 max; backlogs -> 0).
- Transparent probability delta calculations without guaranteeing placement.
"""
from __future__ import annotations
from uuid import UUID
import numpy as np
import pandas as pd
from sqlalchemy.orm import Session

from app.models.tables import Student
from app.ml.predict import load_oa_artifacts, assemble_student_features


IMMUTABLE_FEATURES = {
    "marks_10",
    "marks_12",
    "branch",
    "prior_oa_appeared",
    "prior_oa_cleared",
    "prior_oa_clear_rate",
    "min_cgpa",
    "max_active_backlogs",
    "company_track",
}


def generate_counterfactuals(
    db: Session,
    student_id: UUID,
    target_track: str = "PRODUCT",
    company_id: UUID | None = None,
) -> dict:
    """Generate constrained, realistic counterfactual simulations for a student."""
    model, preprocessor, metadata = load_oa_artifacts()
    if model is None or preprocessor is None or metadata is None:
        return {
            "available": False,
            "message": "Counterfactual recommendations require a trained OA model.",
            "current_probability": None,
            "recommendations": [],
        }

    student = db.get(Student, student_id)
    if not student:
        return {
            "available": False,
            "message": "Student not found.",
            "current_probability": None,
            "recommendations": [],
        }

    base_df = assemble_student_features(db, student, target_track, company_id=company_id)
    base_trans = preprocessor.transform(base_df)
    base_proba = float(model.predict_proba(base_trans)[0][1]) if hasattr(model, "predict_proba") else float(model.predict(base_trans)[0])
    base_score = int(round(base_proba * 100))

    simulations = []
    advisories = []

    # 1. Actionable: Clear Active Backlogs (Current -> 0)
    curr_backlogs_raw = base_df["active_backlogs"].iloc[0]
    curr_backlogs = int(curr_backlogs_raw) if curr_backlogs_raw is not None and not np.isnan(curr_backlogs_raw) else 0
    if curr_backlogs > 0:
        cf_df = base_df.copy()
        cf_df["active_backlogs"] = 0
        cf_proba = float(model.predict_proba(preprocessor.transform(cf_df))[0][1])
        lift = int(round((cf_proba - base_proba) * 100))
        if lift > 0:
            simulations.append({
                "factor": "Active Backlogs",
                "action": "Clear all active backlogs before recruitment window",
                "current_value": f"{curr_backlogs} backlogs",
                "target_value": "0 backlogs",
                "projected_score": int(round(cf_proba * 100)),
                "projected_lift": f"+{lift}%",
                "effort": "HIGH",
            })

    # 2. Actionable: Aptitude Score Boost (Bounded +5 to +15 max)
    curr_apt = base_df["aptitude_score"].iloc[0]
    if curr_apt is None or np.isnan(curr_apt):
        advisories.append({
            "factor": "Quantitative Aptitude",
            "action": "Complete an aptitude assessment first so an evidence-based improvement path can be estimated.",
            "current_value": "Unassessed",
            "target_value": "Complete Diagnostic Test",
            "projected_score": base_score,
            "projected_lift": "Pending Evidence",
            "effort": "LOW",
        })
    else:
        curr_apt_val = float(curr_apt)
        if curr_apt_val < 85:
            # Bounded realistic step (+10 to +15 points max)
            increment = min(15.0, 90.0 - curr_apt_val)
            target_apt = round(curr_apt_val + increment, 1)
            cf_df = base_df.copy()
            cf_df["aptitude_score"] = target_apt
            cf_proba = float(model.predict_proba(preprocessor.transform(cf_df))[0][1])
            lift = int(round((cf_proba - base_proba) * 100))
            if lift > 0:
                simulations.append({
                    "factor": "Quantitative Aptitude",
                    "action": "Complete speed math & numerical ability remediation modules",
                    "current_value": f"{int(round(curr_apt_val))}/100",
                    "target_value": f"{int(round(target_apt))}/100",
                    "projected_score": int(round(cf_proba * 100)),
                    "projected_lift": f"+{lift}%",
                    "effort": "MEDIUM",
                })

    # 3. Actionable: DSA Problem-Solving Boost (Bounded +5 to +15 max)
    curr_dsa = base_df["dsa_score"].iloc[0]
    if curr_dsa is None or np.isnan(curr_dsa):
        advisories.append({
            "factor": "Data Structures & Algorithms",
            "action": "Complete a DSA assessment first so an evidence-based improvement path can be estimated.",
            "current_value": "Unassessed",
            "target_value": "Complete Diagnostic Test",
            "projected_score": base_score,
            "projected_lift": "Pending Evidence",
            "effort": "MEDIUM",
        })
    else:
        curr_dsa_val = float(curr_dsa)
        if curr_dsa_val < 85:
            increment = min(15.0, 92.0 - curr_dsa_val)
            target_dsa = round(curr_dsa_val + increment, 1)
            cf_df = base_df.copy()
            cf_df["dsa_score"] = target_dsa
            cf_proba = float(model.predict_proba(preprocessor.transform(cf_df))[0][1])
            lift = int(round((cf_proba - base_proba) * 100))
            if lift > 0:
                simulations.append({
                    "factor": "Data Structures & Algorithms",
                    "action": "Target Medium-difficulty DP, Graph, and Tree patterns on coding platforms",
                    "current_value": f"{int(round(curr_dsa_val))}/100",
                    "target_value": f"{int(round(target_dsa))}/100",
                    "projected_score": int(round(cf_proba * 100)),
                    "projected_lift": f"+{lift}%",
                    "effort": "HIGH",
                })

    # 4. Actionable: Logical Reasoning Boost (Bounded +5 to +15 max)
    curr_reas = base_df["reasoning_score"].iloc[0]
    if curr_reas is None or np.isnan(curr_reas):
        advisories.append({
            "factor": "Logical Reasoning",
            "action": "Complete a reasoning assessment first so an evidence-based improvement path can be estimated.",
            "current_value": "Unassessed",
            "target_value": "Complete Diagnostic Test",
            "projected_score": base_score,
            "projected_lift": "Pending Evidence",
            "effort": "LOW",
        })
    else:
        curr_reas_val = float(curr_reas)
        if curr_reas_val < 85:
            increment = min(15.0, 88.0 - curr_reas_val)
            target_reas = round(curr_reas_val + increment, 1)
            cf_df = base_df.copy()
            cf_df["reasoning_score"] = target_reas
            cf_proba = float(model.predict_proba(preprocessor.transform(cf_df))[0][1])
            lift = int(round((cf_proba - base_proba) * 100))
            if lift > 0:
                simulations.append({
                    "factor": "Logical Reasoning",
                    "action": "Practice analytical deduction and critical reasoning problem sets",
                    "current_value": f"{int(round(curr_reas_val))}/100",
                    "target_value": f"{int(round(target_reas))}/100",
                    "projected_score": int(round(cf_proba * 100)),
                    "projected_lift": f"+{lift}%",
                    "effort": "LOW",
                })

    # Sort simulated improvements by highest projected lift
    simulations.sort(key=lambda s: int(s["projected_lift"].replace("+", "").replace("%", "")), reverse=True)

    # Combined recommendations: prioritized measurable lifts first, then diagnostic advisories
    all_recommendations = (simulations + advisories)[:3]

    return {
        "available": True,
        "current_score": base_score,
        "current_probability": round(base_proba, 2),
        "recommendations": all_recommendations,
        "disclaimer": "Simulations represent estimated model sensitivity based on historical recruitment records and do not guarantee selection.",
    }
