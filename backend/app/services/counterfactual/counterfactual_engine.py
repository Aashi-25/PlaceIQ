"""
counterfactual_engine.py — Constrained Counterfactual Recommendation Engine

Generates realistic, actionable suggestions for students to improve OA clearance readiness.
Enforces:
- Strict division between immutable (10th, 12th, past OAs, branch) and actionable (aptitude, DSA, reasoning, backlogs) features.
- Realistic incremental step bounds (never suggests impossible leaps like 30 -> 100).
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

    base_df = assemble_student_features(db, student, target_track)
    base_trans = preprocessor.transform(base_df)
    base_proba = float(model.predict_proba(base_trans)[0][1])
    base_score = int(round(base_proba * 100))

    simulations = []

    # 1. Actionable: Clear Active Backlogs
    curr_backlogs = int(base_df["active_backlogs"].iloc[0])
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

    # 2. Actionable: Aptitude Score Boost
    curr_apt = base_df["aptitude_score"].iloc[0]
    curr_apt_val = float(curr_apt) if curr_apt is not None and not np.isnan(curr_apt) else 50.0
    if curr_apt_val < 85:
        target_apt = min(90.0, curr_apt_val + 15.0)
        cf_df = base_df.copy()
        cf_df["aptitude_score"] = target_apt
        cf_proba = float(model.predict_proba(preprocessor.transform(cf_df))[0][1])
        lift = int(round((cf_proba - base_proba) * 100))
        if lift > 0:
            simulations.append({
                "factor": "Quantitative Aptitude",
                "action": "Complete speed math & numerical ability remediation modules",
                "current_value": f"{int(curr_apt_val)}/100",
                "target_value": f"{int(target_apt)}/100",
                "projected_score": int(round(cf_proba * 100)),
                "projected_lift": f"+{lift}%",
                "effort": "MEDIUM",
            })

    # 3. Actionable: DSA Problem-Solving Boost
    curr_dsa = base_df["dsa_score"].iloc[0]
    curr_dsa_val = float(curr_dsa) if curr_dsa is not None and not np.isnan(curr_dsa) else 50.0
    if curr_dsa_val < 85:
        target_dsa = min(92.0, curr_dsa_val + 18.0)
        cf_df = base_df.copy()
        cf_df["dsa_score"] = target_dsa
        cf_proba = float(model.predict_proba(preprocessor.transform(cf_df))[0][1])
        lift = int(round((cf_proba - base_proba) * 100))
        if lift > 0:
            simulations.append({
                "factor": "Data Structures & Algorithms",
                "action": "Target Medium-difficulty DP, Graph, and Tree patterns on coding platforms",
                "current_value": f"{int(curr_dsa_val)}/100",
                "target_value": f"{int(target_dsa)}/100",
                "projected_score": int(round(cf_proba * 100)),
                "projected_lift": f"+{lift}%",
                "effort": "HIGH",
            })

    # 4. Actionable: Logical Reasoning Boost
    curr_reas = base_df["reasoning_score"].iloc[0]
    curr_reas_val = float(curr_reas) if curr_reas is not None and not np.isnan(curr_reas) else 50.0
    if curr_reas_val < 85:
        target_reas = min(88.0, curr_reas_val + 15.0)
        cf_df = base_df.copy()
        cf_df["reasoning_score"] = target_reas
        cf_proba = float(model.predict_proba(preprocessor.transform(cf_df))[0][1])
        lift = int(round((cf_proba - base_proba) * 100))
        if lift > 0:
            simulations.append({
                "factor": "Logical Reasoning",
                "action": "Practice analytical deduction and critical reasoning problem sets",
                "current_value": f"{int(curr_reas_val)}/100",
                "target_value": f"{int(target_reas)}/100",
                "projected_score": int(round(cf_proba * 100)),
                "projected_lift": f"+{lift}%",
                "effort": "LOW",
            })

    # Sort simulations by highest projected lift
    simulations.sort(key=lambda s: int(s["projected_lift"].replace("+", "").replace("%", "")), reverse=True)

    return {
        "available": True,
        "current_score": base_score,
        "current_probability": round(base_proba, 2),
        "recommendations": simulations[:3],
        "disclaimer": "Simulations represent estimated model sensitivity based on historical institutional recruitment records and do not guarantee selection.",
    }
