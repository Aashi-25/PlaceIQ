"""
shap_service.py — SHAP Explainability Service for Gate 2 OA Model

Explains model-based OA predictions using SHAP values:
- Strictly applied ONLY to the trained machine learning model.
- Uses saved representative training background for LinearExplainer.
- Maps transformed/one-hot features explicitly back to original domain features.
- Never fabricates feature attributions upon exception (returns available=False).
"""
from __future__ import annotations
import logging
from pathlib import Path
from uuid import UUID
import joblib
import numpy as np
import shap
from sqlalchemy.orm import Session

from app.models.tables import Student
from app.ml.predict import load_oa_artifacts, assemble_student_features

logger = logging.getLogger(__name__)

MODEL_DIR = Path(__file__).resolve().parent.parent.parent.parent / "ml_models"

FRIENDLY_NAMES = {
    "aptitude_score": "Aptitude Assessment Score",
    "dsa_score": "DSA & Coding Problem-Solving",
    "reasoning_score": "Logical Reasoning Ability",
    "core_cs_score": "Core CS Fundamentals (DBMS, OS, CN)",
    "prior_oa_clear_rate": "Past OA Clearance Track Record",
    "prior_oa_appeared": "OA Experience & Familiarity",
    "prior_oa_cleared": "Prior OA Clearances",
    "cgpa": "Academic CGPA",
    "active_backlogs": "Active Backlogs Count",
    "marks_10": "10th–12th Board Foundation",
    "marks_12": "10th–12th Board Foundation",
    "board_foundation": "10th–12th Board Foundation",
    "min_cgpa": "Company Cutoff Benchmark",
    "max_active_backlogs": "Company Backlog Policy",
    "company_track": "Target Company Track Difficulty",
    "branch": "Academic Engineering Discipline",
}


def map_transformed_to_original(col_name: str) -> tuple[str, str]:
    """Map a transformed column name back to (root_feature, friendly_label)."""
    clean = col_name.replace("num__", "").replace("cat__", "")
    if clean.startswith("branch_") or clean == "branch":
        return "branch", FRIENDLY_NAMES["branch"]
    if clean.startswith("company_track_") or clean == "company_track":
        return "company_track", FRIENDLY_NAMES["company_track"]
    if clean in FRIENDLY_NAMES:
        return clean, FRIENDLY_NAMES[clean]
    return clean, clean.replace("_", " ").title()


def explain_oa_prediction(
    db: Session,
    student_id: UUID,
    target_track: str = "PRODUCT",
    company_id: UUID | None = None,
) -> dict:
    """Generate SHAP feature attribution explanation for student OA readiness."""
    model, preprocessor, metadata = load_oa_artifacts()
    if model is None or preprocessor is None or metadata is None:
        return {
            "available": False,
            "message": "Explainability is unavailable because the OA model is not yet trained.",
            "positive_contributors": [],
            "negative_contributors": [],
        }

    student = db.get(Student, student_id)
    if not student:
        return {
            "available": False,
            "message": "Student not found.",
            "positive_contributors": [],
            "negative_contributors": [],
        }

    try:
        X_df = assemble_student_features(db, student, target_track, company_id=company_id)
        X_trans = preprocessor.transform(X_df)
        feature_names = preprocessor.get_feature_names_out().tolist()

        # Calculate SHAP values based on model architecture
        if "XGB" in metadata.get("model_name", ""):
            explainer = shap.TreeExplainer(model)
            shap_values = explainer.shap_values(X_trans)
            if isinstance(shap_values, list):
                sv = shap_values[1][0] if len(shap_values) > 1 else shap_values[0][0]
            elif len(shap_values.shape) == 2:
                sv = shap_values[0]
            else:
                sv = shap_values
        else:
            # LinearExplainer with saved representative training background
            bg_path = MODEL_DIR / "oa_shap_background.joblib"
            demo_bg_path = MODEL_DIR / "demo" / "oa_shap_background.joblib"
            inst_bg_path = MODEL_DIR / "institutional" / "oa_shap_background.joblib"

            background = None
            for p in [inst_bg_path, demo_bg_path, bg_path]:
                if p.exists():
                    try:
                        background = joblib.load(p)
                        break
                    except Exception:
                        pass
            if background is None:
                background = np.zeros((1, X_trans.shape[1]))

            explainer = shap.LinearExplainer(model, background)
            shap_values = explainer.shap_values(X_trans)
            sv = shap_values[0] if (hasattr(shap_values, "shape") and len(shap_values.shape) == 2) else shap_values

    except Exception as e:
        logger.warning("SHAP explanation failed for student %s: %s", student_id, e, exc_info=True)
        # NEVER return fabricated attribution
        return {
            "available": False,
            "message": "Explanation unavailable for this prediction.",
            "positive_contributors": [],
            "negative_contributors": [],
        }

    # Aggregate contributions by human-readable root feature
    def _num(col: str) -> float | None:
        if col not in X_df.columns:
            return None
        v = X_df[col].iloc[0]
        if v is None or (isinstance(v, float) and np.isnan(v)):
            return None
        try:
            return float(v)
        except (TypeError, ValueError):
            return None

    student_cgpa = _num("cgpa")
    target_min_cgpa = _num("min_cgpa")
    student_backlogs = _num("active_backlogs")
    target_max_backlogs = _num("max_active_backlogs")
    oa_appeared = _num("prior_oa_appeared") or 0.0
    oa_cleared = _num("prior_oa_cleared") or 0.0
    oa_rate = _num("prior_oa_clear_rate")

    def _describe(col: str, raw_val) -> str | None:
        if raw_val is None or (isinstance(raw_val, float) and np.isnan(raw_val)):
            return None
        if col in ("aptitude_score", "reasoning_score", "dsa_score", "core_cs_score"):
            return f"Score: {float(raw_val):.1f}/100"
        if col in ("marks_10", "marks_12", "board_foundation"):
            m10 = _num("marks_10")
            m12 = _num("marks_12")
            parts = []
            if m10 is not None:
                parts.append(f"10th: {m10:.1f}%")
            if m12 is not None:
                parts.append(f"12th: {m12:.1f}%")
            return " · ".join(parts) if parts else f"Board score: {float(raw_val):.1f}%"
        if col == "cgpa":
            return f"Your CGPA: {float(raw_val):.2f}"
        if col == "prior_oa_appeared":
            return f"{int(oa_cleared)}/{int(oa_appeared)} OAs cleared" if oa_appeared > 0 else "No prior OAs"
        if col == "prior_oa_cleared":
            return f"{int(oa_cleared)}/{int(oa_appeared)} OAs cleared" if oa_appeared > 0 else None
        if col == "prior_oa_clear_rate":
            return f"{int(round(float(raw_val) * 100))}% clearance rate"
        if col == "min_cgpa":
            return f"Drive cutoff: {float(raw_val):.1f} CGPA"
        return None

    feature_impacts: dict[str, dict] = {}
    for f_name, value in zip(feature_names, sv):
        root_col, friendly = map_transformed_to_original(f_name)
        raw_val = X_df[root_col].iloc[0] if root_col in X_df.columns else None

        # Merge 10th and 12th board marks into a single combined foundation feature
        agg_key = "board_foundation" if root_col in ("marks_10", "marks_12") else root_col

        if agg_key == "board_foundation":
            m10 = _num("marks_10")
            m12 = _num("marks_12")
            raw_parts = []
            if m10 is not None:
                raw_parts.append(f"10th: {m10:.1f}%")
            if m12 is not None:
                raw_parts.append(f"12th: {m12:.1f}%")
            raw_str = " · ".join(raw_parts) if raw_parts else None
        else:
            raw_str = None
            if raw_val is not None:
                if isinstance(raw_val, float):
                    raw_str = f"{raw_val:.1f}" if not np.isnan(raw_val) else None
                else:
                    raw_str = str(raw_val)

        if agg_key not in feature_impacts:
            feature_impacts[agg_key] = {
                "feature": friendly,
                "raw_name": agg_key,
                "impact": float(value),
                "raw_value": raw_str,
                "description": _describe(agg_key, raw_val),
            }
        else:
            feature_impacts[agg_key]["impact"] += float(value)

    def _is_valid_hurdle(item: dict) -> bool:
        """Exclude policy/context features the student already satisfies or cannot lack."""
        col = item["raw_name"]
        if col == "min_cgpa" and student_cgpa is not None and target_min_cgpa is not None:
            if student_cgpa >= target_min_cgpa:
                return False
        if col == "max_active_backlogs" and student_backlogs is not None and target_max_backlogs is not None:
            if student_backlogs <= target_max_backlogs:
                return False
        if col in ("branch", "company_track"):
            return False
        if col == "prior_oa_cleared" and oa_rate is not None and oa_rate >= 0.5:
            return False
        if col == "prior_oa_cleared" and oa_appeared > 0 and feature_impacts.get("prior_oa_appeared", {}).get("impact", 0) > 0:
            return False
        return True

    contributions = list(feature_impacts.values())
    contributions.sort(key=lambda x: abs(x["impact"]), reverse=True)
    positives = [c for c in contributions if c["impact"] > 0.01][:3]
    negatives = [c for c in contributions if c["impact"] < -0.01 and _is_valid_hurdle(c)][:3]

    return {
        "available": True,
        "model_version": metadata.get("model_version"),
        "model_name": metadata.get("model_name"),
        "positive_contributors": positives,
        "negative_contributors": negatives,
        "summary": _build_summary(positives, negatives),
    }


def _build_summary(positives: list[dict], negatives: list[dict]) -> str:
    parts = []
    if positives:
        top_pos = positives[0]["feature"]
        parts.append(f"Strengthened primarily by your {top_pos}")
    if negatives:
        top_neg = negatives[0]["feature"]
        parts.append(f"impacted by {top_neg}")
    if not parts:
        return "Balanced performance profile across academic and technical benchmarks."
    return ", but ".join(parts) + "."
