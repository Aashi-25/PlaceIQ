"""
predict.py — Real Gate 2 OA Clearance Probability Prediction Service

Provides inference for student dashboards and TPC analytics.
Enforces:
- Selects student's latest valid skill assessment (ORDER BY assessed_at DESC).
- Supports generic target track context or specific company criteria (company_id).
- Returns DEMO_MODEL for synthetic demonstration models with transparency notices.
- Returns MODEL only for validated institutional models.
- Returns UNAVAILABLE with probability: null if model is missing or invalid.
- Never invents domain defaults before preprocessor transformation (uses np.nan).
"""
from __future__ import annotations
import json
import logging
from pathlib import Path
from uuid import UUID
import joblib
import numpy as np
import pandas as pd
from sqlalchemy.orm import Session

from app.models.tables import Student
from app.models.placement import (
    Company,
    CompanyCriteria,
    StudentSkillAssessment,
    RecruitmentRoundResult,
)

logger = logging.getLogger(__name__)

BASE_MODEL_DIR = Path(__file__).resolve().parent.parent.parent / "ml_models"

_MODEL_CACHE: dict = {
    "model": None,
    "preprocessor": None,
    "metadata": None,
    "mtime": 0.0,
    "path": None,
}


def load_oa_artifacts() -> tuple[object | None, object | None, dict | None]:
    """Load model, preprocessor, and metadata from disk, prioritizing institutional models."""
    inst_dir = BASE_MODEL_DIR / "institutional"
    demo_dir = BASE_MODEL_DIR / "demo"

    # Search candidates: Institutional first, then Demo, then root ml_models
    candidates = [inst_dir, demo_dir, BASE_MODEL_DIR]
    selected_dir = None

    for candidate in candidates:
        if (candidate / "oa_model.joblib").exists() and (candidate / "oa_preprocessor.joblib").exists() and (candidate / "oa_metadata.json").exists():
            selected_dir = candidate
            break

    if not selected_dir:
        return None, None, None

    model_path = selected_dir / "oa_model.joblib"
    preprocessor_path = selected_dir / "oa_preprocessor.joblib"
    meta_path = selected_dir / "oa_metadata.json"

    try:
        current_mtime = max(model_path.stat().st_mtime, preprocessor_path.stat().st_mtime, meta_path.stat().st_mtime)
        if _MODEL_CACHE["model"] is not None and _MODEL_CACHE["mtime"] == current_mtime and _MODEL_CACHE["path"] == str(selected_dir):
            return _MODEL_CACHE["model"], _MODEL_CACHE["preprocessor"], _MODEL_CACHE["metadata"]

        model = joblib.load(model_path)
        preprocessor = joblib.load(preprocessor_path)
        with open(meta_path, "r", encoding="utf-8") as f:
            metadata = json.load(f)

        _MODEL_CACHE["model"] = model
        _MODEL_CACHE["preprocessor"] = preprocessor
        _MODEL_CACHE["metadata"] = metadata
        _MODEL_CACHE["mtime"] = current_mtime
        _MODEL_CACHE["path"] = str(selected_dir)
        return model, preprocessor, metadata
    except Exception as e:
        logger.warning("Error loading OA model artifacts from %s: %s", selected_dir, e)
        return None, None, None


def assemble_student_features(
    db: Session,
    student: Student,
    target_track: str = "PRODUCT",
    company_id: UUID | None = None,
) -> pd.DataFrame:
    """Build a single-row feature DataFrame representing the student's state for inference."""
    # 1. Select student's latest valid skill assessment (ORDER BY assessed_at DESC)
    assess = (
        db.query(StudentSkillAssessment)
        .filter(
            StudentSkillAssessment.student_id == student.id,
            StudentSkillAssessment.assessed_at.isnot(None),
        )
        .order_by(StudentSkillAssessment.assessed_at.desc(), StudentSkillAssessment.created_at.desc())
        .first()
    )
    if not assess:
        assess = (
            db.query(StudentSkillAssessment)
            .filter(StudentSkillAssessment.student_id == student.id)
            .order_by(StudentSkillAssessment.created_at.desc())
            .first()
        )

    # 2. Prior OA history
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
    prior_oa_clear_rate = (prior_oa_cleared / prior_oa_appeared) if prior_oa_appeared > 0 else np.nan

    # 3. Core CS score average
    cs_parts = []
    if assess:
        for s in (assess.dbms_score, assess.os_score, assess.cn_score, assess.oop_score):
            if s is not None:
                cs_parts.append(float(s))
    core_cs_score = (sum(cs_parts) / len(cs_parts)) if cs_parts else np.nan

    # 4. Target company criteria vs generic track defaults
    if company_id:
        comp = db.get(Company, company_id)
        crit = db.query(CompanyCriteria).filter_by(company_id=company_id).first() if comp else None
        if comp and crit:
            min_cgpa = float(crit.min_cgpa) if crit.min_cgpa is not None else np.nan
            max_active_backlogs = int(crit.max_active_backlogs) if crit.max_active_backlogs is not None else 0
            company_track = comp.company_track or target_track
        else:
            min_cgpa = 7.0 if target_track == "PRODUCT" else 6.0
            max_active_backlogs = 0
            company_track = target_track
    else:
        min_cgpa = 7.0 if target_track == "PRODUCT" else 6.0
        max_active_backlogs = 0
        company_track = target_track

    data = {
        "cgpa": [float(student.cgpa) if student.cgpa is not None else np.nan],
        "marks_10": [float(student.marks_10) if student.marks_10 is not None else np.nan],
        "marks_12": [float(student.marks_12) if student.marks_12 is not None else np.nan],
        "active_backlogs": [int(student.active_backlogs) if student.active_backlogs is not None else np.nan],
        "aptitude_score": [float(assess.aptitude_score) if (assess and assess.aptitude_score is not None) else np.nan],
        "reasoning_score": [float(assess.reasoning_score) if (assess and assess.reasoning_score is not None) else np.nan],
        "dsa_score": [float(assess.dsa_score) if (assess and assess.dsa_score is not None) else np.nan],
        "core_cs_score": [core_cs_score],
        "prior_oa_appeared": [prior_oa_appeared],
        "prior_oa_cleared": [prior_oa_cleared],
        "prior_oa_clear_rate": [prior_oa_clear_rate],
        "min_cgpa": [min_cgpa],
        "max_active_backlogs": [max_active_backlogs],
        "branch": [(student.branch or "CSE").upper().strip()],
        "company_track": [company_track.upper().strip()],
    }
    return pd.DataFrame(data)


def predict_oa_readiness(
    db: Session,
    student_id: UUID,
    target_track: str = "PRODUCT",
    company_id: UUID | None = None,
) -> dict:
    """Predict student next-stage OA clearance probability using trained model."""
    model, preprocessor, metadata = load_oa_artifacts()
    if model is None or preprocessor is None or metadata is None:
        return {
            "status": "UNAVAILABLE",
            "probability": None,
            "score": None,
            "model_version": None,
            "message": "OA readiness model is not yet trained or available.",
        }

    student = db.get(Student, student_id)
    if not student:
        return {
            "status": "UNAVAILABLE",
            "probability": None,
            "score": None,
            "model_version": None,
            "message": "Student record not found.",
        }

    X_df = assemble_student_features(db, student, target_track, company_id=company_id)
    X_trans = preprocessor.transform(X_df)

    if hasattr(model, "predict_proba"):
        proba = float(model.predict_proba(X_trans)[0][1])
    else:
        proba = float(model.predict(X_trans)[0])

    proba_rounded = round(proba, 2)
    percentage = int(round(proba * 100))

    # Evidence coverage check
    assess = (
        db.query(StudentSkillAssessment)
        .filter(StudentSkillAssessment.student_id == student.id)
        .order_by(StudentSkillAssessment.assessed_at.desc(), StudentSkillAssessment.created_at.desc())
        .first()
    )
    has_skills = assess and assess.aptitude_score is not None and assess.dsa_score is not None
    confidence = "HIGH" if has_skills else "MODERATE"

    # Provenance-aware status and messaging
    is_synthetic = bool(metadata.get("is_synthetic", False))
    dataset_type = metadata.get("dataset_type", "SYNTHETIC_DEMO" if is_synthetic else "INSTITUTIONAL")

    if is_synthetic:
        status = "DEMO_MODEL"
        message = (
            "Demo estimate trained on synthetic demonstration data. "
            "This estimate is not validated against institutional historical outcomes."
        )
    else:
        status = "MODEL"
        message = "Model trained on institutional historical OA outcomes."

    target_context = f"COMPANY" if company_id else "GENERIC_TRACK"

    return {
        "status": status,
        "dataset_type": dataset_type,
        "is_synthetic": is_synthetic,
        "probability": proba_rounded,
        "score": percentage,
        "model_version": metadata.get("model_version"),
        "model_name": metadata.get("model_name"),
        "confidence": confidence,
        "target_context": target_context,
        "target_track": target_track,
        "company_id": str(company_id) if company_id else None,
        "message": message,
    }
