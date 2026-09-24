"""
marks.py — Marks CSV upload & list endpoints
"""

import io
import pandas as pd
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from sqlalchemy.orm import Session

from app.db import get_db
from app.models.tables import Student, Mark
from app.schemas.schemas import MarkOut, UploadResultResponse

router = APIRouter(prefix="/marks", tags=["Marks"])


def get_or_create_student(enrollment_no: str, db: Session) -> Student:
    clean_no = str(enrollment_no).strip()
    student = db.query(Student).filter(Student.enrollment_no == clean_no).first()
    if not student:
        student = Student(
            name=f"Student {clean_no}",
            enrollment_no=clean_no,
            department="General",
            semester=1,
            risk_level="low",
        )
        db.add(student)
        db.commit()
        db.refresh(student)
    return student


@router.post("/upload", response_model=UploadResultResponse)
async def upload_marks_csv(
    file: UploadFile = File(..., description="CSV with columns: student_id, exam_type, subject, marks_obtained, max_marks"),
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
    required_cols = {"student_id", "exam_type", "subject", "marks_obtained", "max_marks"}
    missing = required_cols - set(df.columns)
    if missing:
        raise HTTPException(status_code=400, detail=f"Missing required CSV columns: {', '.join(missing)}")

    rows_received = len(df)
    accepted_rows = []
    rejected_reasons = []

    for idx, row in df.iterrows():
        row_num = idx + 1
        raw_student_id = str(row.get("student_id", "")).strip()
        exam_type = str(row.get("exam_type", "")).strip()
        subject = str(row.get("subject", "")).strip()

        if not raw_student_id or raw_student_id.lower() in ("nan", "null", ""):
            rejected_reasons.append({"row": row_num, "reason": "Missing student_id"})
            continue

        try:
            obtained = float(row.get("marks_obtained"))
            max_m = float(row.get("max_marks"))
        except (ValueError, TypeError):
            rejected_reasons.append({"row": row_num, "student_id": raw_student_id, "reason": "Non-numeric marks"})
            continue

        if obtained < 0 or max_m <= 0 or obtained > max_m:
            rejected_reasons.append({"row": row_num, "student_id": raw_student_id, "reason": f"Invalid marks range: {obtained}/{max_m}"})
            continue

        student = get_or_create_student(raw_student_id, db)
        mark_record = Mark(
            student_id=student.id,
            subject=subject if subject else "General",
            exam_type=exam_type if exam_type else "Final",
            marks_obtained=obtained,
            max_marks=max_m,
        )
        db.add(mark_record)
        accepted_rows.append({
            "student_id": raw_student_id,
            "subject": subject,
            "exam_type": exam_type,
            "marks_obtained": obtained,
            "max_marks": max_m
        })

    db.commit()

    return UploadResultResponse(
        message=f"Successfully processed marks CSV. Accepted {len(accepted_rows)} of {rows_received} rows.",
        rows_received=rows_received,
        rows_accepted=len(accepted_rows),
        rows_rejected=len(rejected_reasons),
        rejected_reasons=rejected_reasons[:20],
        preview=accepted_rows[:5],
    )


@router.get("/", response_model=list[MarkOut])
async def list_marks(
    student_id: str | None = None,
    db: Session = Depends(get_db),
):
    query = db.query(Mark)
    if student_id:
        query = query.filter(Mark.student_id == student_id)
    return query.all()
