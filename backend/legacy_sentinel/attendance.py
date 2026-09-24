"""
attendance.py — Attendance CSV upload & list endpoints
"""

import io
import pandas as pd
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from sqlalchemy.orm import Session

from app.db import get_db
from app.models.tables import Student, Attendance
from app.schemas.schemas import AttendanceOut, UploadResultResponse

router = APIRouter(prefix="/attendance", tags=["Attendance"])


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
async def upload_attendance_csv(
    file: UploadFile = File(..., description="CSV with columns: student_id, month, attendance_percent"),
    db: Session = Depends(get_db),
):
    if not file.filename.endswith(".csv"):
        raise HTTPException(status_code=400, detail="File must be a CSV.")

    contents = await file.read()
    try:
        df = pd.read_csv(io.BytesIO(contents))
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to parse CSV: {str(e)}")

    # Clean column names
    df.columns = [c.strip().lower() for c in df.columns]
    required_cols = {"student_id", "month", "attendance_percent"}
    missing = required_cols - set(df.columns)
    if missing:
        raise HTTPException(status_code=400, detail=f"Missing required CSV columns: {', '.join(missing)}")

    rows_received = len(df)
    accepted_rows = []
    rejected_reasons = []

    for idx, row in df.iterrows():
        row_num = idx + 1
        raw_student_id = str(row.get("student_id", "")).strip()
        month = str(row.get("month", "")).strip()
        raw_pct = row.get("attendance_percent")

        if not raw_student_id or raw_student_id.lower() in ("nan", "null", ""):
            rejected_reasons.append({"row": row_num, "reason": "Missing student_id"})
            continue

        try:
            att_pct = float(raw_pct)
        except (ValueError, TypeError):
            rejected_reasons.append({"row": row_num, "student_id": raw_student_id, "reason": f"Invalid numeric attendance_percent: {raw_pct}"})
            continue

        if att_pct < 0.0 or att_pct > 100.0:
            rejected_reasons.append({"row": row_num, "student_id": raw_student_id, "reason": f"attendance_percent out of range (0-100): {att_pct}"})
            continue

        student = get_or_create_student(raw_student_id, db)
        att_record = Attendance(
            student_id=student.id,
            month=month if month else "Overall",
            attendance_percent=att_pct,
        )
        db.add(att_record)
        accepted_rows.append({
            "student_id": raw_student_id,
            "month": month,
            "attendance_percent": att_pct
        })

    db.commit()

    return UploadResultResponse(
        message=f"Successfully processed attendance CSV. Accepted {len(accepted_rows)} of {rows_received} rows.",
        rows_received=rows_received,
        rows_accepted=len(accepted_rows),
        rows_rejected=len(rejected_reasons),
        rejected_reasons=rejected_reasons[:20],
        preview=accepted_rows[:5],
    )


@router.get("/", response_model=list[AttendanceOut])
async def list_attendance(
    student_id: str | None = None,
    db: Session = Depends(get_db),
):
    query = db.query(Attendance)
    if student_id:
        query = query.filter(Attendance.student_id == student_id)
    return query.all()
