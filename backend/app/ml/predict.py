"""
predict.py — Real Gate 2 OA Clearance Probability Prediction Service

Provides real model-based inference for student dashboards and TPC analytics.
Returns:
- status: "MODEL" with calibrated probability when model artifacts exist.
- status: "UNAVAILABLE" with probability: null if model artifacts do not exist.
Never fabricates fake percentages or labels heuristic scores as ML.
"""
from __future__ import annotations
import json
from pathlib import Path
from uuid import UUID
import joblib
import numpy as np
import pandas as pd
from sqlalchemy.orm import Session

from app.models.tables import Student
from app.models.placement import (
    StudentSkillAssessment,
    StudentDeveloperProfile,
    RecruitmentRoundResult,
)
from app.services.platforms.normalization import competitive_coding_score

MODEL_DIR = Path(__file__).resolve().parent.parent.parent / "ml_models"

_MODEL_CACHE = {
    "model": None,
    "preprocessor": None,
    "metadata": None,
    "mtime": 0.0,
}


def load_oa_artifacts() -> tuple[object | None, object | None, dict | None]:
    """Load model, preprocessor, and metadata from disk with cached mtime checks."""
    model_path = MODEL_DIR / "oa_model.joblib"
    preprocessor_path = MODEL_DIR / "oa_preprocessor.joblib"
    meta_path = MODEL_DIR / "oa_metadata.json"

    if not (model_path.exists() and preprocessor_path.exists() and meta_path.exists()):
        return None, None, None

    try:
        current_mtime = max(model_path.stat().st_mtime, preprocessor_path.stat().st_mtime)
        if _MODEL_CACHE["model"] is not None and _MODEL_CACHE["mtime"] == current_mtime:
            return _MODEL_CACHE["model"], _MODEL_CACHE["preprocessor"], _MODEL_CACHE["metadata"]

        model = joblib.load(model_path)
        preprocessor = joblib.load(preprocessor_path)
        with open(meta_path, "r", encoding="utf-8") as f:
            metadata = json.load(f)

        _MODEL_CACHE["model"] = model
        _MODEL_CACHE["preprocessor"] = preprocessor
        _MODEL_CACHE["metadata"] = metadata
        _MODEL_CACHE["mtime"] = current_mtime
        return model, preprocessor, metadata
    except Exception:
        return None, None, None


def assemble_student_features(
    db: Session,
    student: Student,
    target_track: str = "PRODUCT",
) -> pd.DataFrame:
    """Build a single-row feature DataFrame representing the student's current state."""
    assess = db.query(StudentSkillAssessment).filter(StudentSkillAssessment.student_id == student.id).first()
    dev = db.query(StudentDeveloperProfile).filter(StudentDeveloperProfile.student_id == student.id).first()

    # Prior OA history
    oa_history = (
        db.query(RecruitmentRoundResult)
        .filter(
            RecruitmentRoundResult.student_id == student.id,
            RecruitmentRoundResult.round_name == "OA",
            RecruitmentRoundResult.appeared.is_(True),
        )
        .all()
    )
    prior_oa_appeared = len(oa_history)
    prior_oa_cleared = sum(1 for h in oa_history if h.status == "CLEARED")
    prior_oa_clear_rate = (prior_oa_cleared / prior_oa_appeared) if prior_oa_appeared > 0 else 0.5

    # Core CS average
    cs_parts = []
    if assess:
        for s in (assess.dbms_score, assess.os_score, assess.cn_score, assess.oop_score):
            if s is not None:
                cs_parts.append(float(s))
    core_cs_score = (sum(cs_parts) / len(cs_parts)) if cs_parts else None

    # Competitive coding normalized score
    comp_signal = None
    if dev:
        res = competitive_coding_score({
            "leetcode_contest_rating": dev.leetcode_contest_rating,
            "leetcode_total_solved": dev.leetcode_total_solved,
            "codeforces_rating": dev.codeforces_rating,
            "codechef_rating": dev.codechef_rating,
        })
        comp_signal = res.get("score")

    data = {
        "cgpa": [float(student.cgpa) if student.cgpa is not None else 6.5],
        "marks_10": [float(student.marks_10) if student.marks_10 is not None else 60.0],
        "marks_12": [float(student.marks_12) if student.marks_12 is not None else 60.0],
        "active_backlogs": [int(student.active_backlogs) if student.active_backlogs is not None else 0],
        "aptitude_score": [float(assess.aptitude_score) if (assess and assess.aptitude_score is not None) else None],
        "reasoning_score": [float(assess.reasoning_score) if (assess and assess.reasoning_score is not None) else None],
        "dsa_score": [float(assess.dsa_score) if (assess and assess.dsa_score is not None) else None],
        "core_cs_score": [core_cs_score],
        "competitive_coding_score": [comp_signal],
        "prior_oa_appeared": [prior_oa_appeared],
        "prior_oa_cleared": [prior_oa_cleared],
        "prior_oa_clear_rate": [prior_oa_clear_rate],
        "min_cgpa": [7.0 if target_track == "PRODUCT" else 6.0],
        "max_active_backlogs": [0],
        "branch": [(student.branch or "CSE").upper().strip()],
        "company_track": [target_track.upper().strip()],
    }
    return pd.DataFrame(data)


def predict_oa_readiness(
    db: Session,
    student_id: UUID,
    target_track: str = "PRODUCT",
) -> dict:
    """Predict student next-stage OA clearance probability using trained model."""
    model, preprocessor, metadata = load_oa_artifacts()
    if model is None or preprocessor is None or metadata is None:
        return {
            "status": "UNAVAILABLE",
            "probability": None,
            "model_version": None,
            "message": "OA prediction model is not trained yet on institutional recruitment records.",
        }

    student = db.get(Student, student_id)
    if not student:
        return {
            "status": "UNAVAILABLE",
            "probability": None,
            "model_version": None,
            "message": "Student record not found.",
        }

    X_df = assemble_student_features(db, student, target_track)
    X_trans = preprocessor.transform(X_df)

    if hasattr(model, "predict_proba"):
        proba = float(model.predict_proba(X_trans)[0][1])
    else:
        proba = float(model.predict(X_trans)[0])

    proba_rounded = round(proba, 2)
    percentage = int(round(proba * 100))

    # Evaluate confidence based on student evidence completeness
    assess = db.query(StudentSkillAssessment).filter(StudentSkillAssessment.student_id == student.id).first()
    has_skills = assess and assess.aptitude_score is not None and assess.dsa_score is not None
    confidence = "HIGH" if has_skills else "MODERATE"

    return {
        "status": "MODEL",
        "probability": proba_rounded,
        "score": percentage,
        "model_version": metadata.get("model_version"),
        "model_name": metadata.get("model_name"),
        "confidence": confidence,
        "target_track": target_track,
        "message": "Estimated probability of clearing an OA stage based on historical institutional data.",
    }
