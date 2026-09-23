"""
validation.py — Validation Ground Truth & Accuracy Router

Provides endpoints for:
1. POST /validation/upload-labels — Ingest CSV with ground truth outcomes (Dropout / Enrolled / Graduate)
2. GET /validation/accuracy — Measure accuracy of Sentinel risk levels against ground truth
"""

import io
import pandas as pd
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from sqlalchemy.orm import Session

from app.db import get_db
from app.models.tables import Student, RiskScore, ValidationLabel
from app.schemas.schemas import UploadResultResponse

router = APIRouter(prefix="/validation", tags=["Validation"])


@router.post("/upload-labels", response_model=UploadResultResponse)
async def upload_validation_labels(
    file: UploadFile = File(..., description="CSV with columns: student_id, actual_outcome"),
    db: Session = Depends(get_db),
):
    if not file.filename.endswith(".csv"):
        raise HTTPException(status_code=400, detail="File must be a CSV.")

    contents = await file.read()
    try:
        df = pd.read_csv(io.BytesIO(contents))
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to parse CSV: {str(e)}")

    df.columns = [c.strip().lower() for c in df.columns]
    required_cols = {"student_id", "actual_outcome"}
    missing = required_cols - set(df.columns)
    if missing:
        raise HTTPException(status_code=400, detail=f"Missing required CSV columns: {', '.join(missing)}")

    rows_received = len(df)
    accepted_rows = []
    rejected_reasons = []

    for idx, row in df.iterrows():
        row_num = idx + 1
        raw_student_id = str(row.get("student_id", "")).strip()
        raw_outcome = str(row.get("actual_outcome", "")).strip()

        if not raw_student_id or raw_student_id.lower() in ("nan", "null", ""):
            rejected_reasons.append({"row": row_num, "reason": "Missing student_id"})
            continue

        if not raw_outcome or raw_outcome.lower() in ("nan", "null", ""):
            rejected_reasons.append({"row": row_num, "student_id": raw_student_id, "reason": "Missing actual_outcome"})
            continue

        # Check existing label
        existing = db.query(ValidationLabel).filter(ValidationLabel.student_id == raw_student_id).first()
        if existing:
            existing.actual_outcome = raw_outcome
        else:
            db.add(ValidationLabel(student_id=raw_student_id, actual_outcome=raw_outcome))

        accepted_rows.append({"student_id": raw_student_id, "actual_outcome": raw_outcome})

    db.commit()

    return UploadResultResponse(
        message=f"Successfully ingested validation ground truth labels. Accepted {len(accepted_rows)} of {rows_received} rows.",
        rows_received=rows_received,
        rows_accepted=len(accepted_rows),
        rows_rejected=len(rejected_reasons),
        rejected_reasons=rejected_reasons[:20],
        preview=accepted_rows[:5],
    )


@router.get("/accuracy")
async def calculate_validation_accuracy(db: Session = Depends(get_db)):
    """
    Evaluates Sentinel risk scores against ground truth validation labels.
    A ground truth "Dropout" is considered correctly identified if Sentinel flagged them as "medium" or "high" risk.
    """
    labels = db.query(ValidationLabel).all()
    if not labels:
        return {
            "message": "No validation labels found. Upload ground truth labels first via POST /validation/upload-labels",
            "total_evaluated": 0,
            "accuracy_percent": 0.0,
        }

    total_evaluated = 0
    correct_dropout_identifications = 0  # Actual Dropout flagged High/Med risk
    correct_non_dropout_identifications = 0  # Actual Enrolled/Graduate flagged Low risk

    dropout_count = 0
    non_dropout_count = 0

    dropout_flagged_high_or_med = 0
    dropout_flagged_low = 0
    non_dropout_flagged_low = 0
    non_dropout_flagged_high_or_med = 0

    for label in labels:
        student = db.query(Student).filter(Student.enrollment_no == label.student_id).first()
        if not student:
            continue

        total_evaluated += 1
        predicted_risk = (student.risk_level or "low").strip().lower()
        actual_outcome = label.actual_outcome.strip().lower()

        if "dropout" in actual_outcome:
            dropout_count += 1
            if predicted_risk in ("high", "medium"):
                correct_dropout_identifications += 1
                dropout_flagged_high_or_med += 1
            else:
                dropout_flagged_low += 1
        else:
            non_dropout_count += 1
            if predicted_risk == "low":
                correct_non_dropout_identifications += 1
                non_dropout_flagged_low += 1
            else:
                non_dropout_flagged_high_or_med += 1

    total_correct = correct_dropout_identifications + correct_non_dropout_identifications
    accuracy_pct = (total_correct / total_evaluated * 100.0) if total_evaluated > 0 else 0.0
    dropout_sensitivity = (correct_dropout_identifications / dropout_count * 100.0) if dropout_count > 0 else 0.0

    return {
        "total_students_evaluated": total_evaluated,
        "overall_accuracy_percent": round(accuracy_pct, 2),
        "dropout_recall_sensitivity_percent": round(dropout_sensitivity, 2),
        "confusion_breakdown": {
            "actual_dropouts": {
                "total": dropout_count,
                "flagged_high_or_medium_risk": dropout_flagged_high_or_med,
                "missed_as_low_risk": dropout_flagged_low,
            },
            "actual_non_dropouts": {
                "total": non_dropout_count,
                "flagged_low_risk": non_dropout_flagged_low,
                "flagged_high_or_medium_risk": non_dropout_flagged_high_or_med,
            },
        },
    }
