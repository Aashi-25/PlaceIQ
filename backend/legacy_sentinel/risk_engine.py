"""
risk_engine.py — Rule-based Student Dropout Risk Engine

Evaluates student attendance, academic marks, and fee payment status against defined thresholds:
  - Attendance < 75%  → +2 points
  - Marks % < 40%     → +2 points
  - Fee Overdue       → +1 point

Score Mapping:
  - 0–1 points → Low Risk    (Normalized score ~ 0.15)
  - 2–3 points → Medium Risk (Normalized score ~ 0.55)
  - 4+ points  → High Risk   (Normalized score ~ 0.85)
"""

import json
from uuid import UUID
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.models.tables import Student, Attendance, Mark, Fee, RiskScore


def calculate_risk(student_id: UUID, db: Session) -> RiskScore:
    """Calculates risk score for a single student and saves it to the database."""
    student = db.query(Student).filter(Student.id == student_id).first()
    if not student:
        raise ValueError(f"Student with ID {student_id} not found.")

    points = 0
    factors = []

    # 1. Attendance Check
    latest_attendance = (
        db.query(Attendance)
        .filter(Attendance.student_id == student_id)
        .order_by(Attendance.created_at.desc())
        .first()
    )
    if latest_attendance is not None:
        att_pct = latest_attendance.attendance_percent
        if att_pct < 75.0:
            points += 2
            factors.append(f"Attendance below threshold ({att_pct:.1f}% < 75.0%)")

    # 2. Academic Marks Check
    marks_records = db.query(Mark).filter(Mark.student_id == student_id).all()
    if marks_records:
        total_obtained = sum(m.marks_obtained for m in marks_records)
        total_max = sum(m.max_marks for m in marks_records)
        if total_max > 0:
            marks_pct = (total_obtained / total_max) * 100.0
            if marks_pct < 40.0:
                points += 2
                factors.append(f"Academic marks below threshold ({marks_pct:.1f}% < 40.0%)")

    # 3. Fee Payment Check
    latest_fee = (
        db.query(Fee)
        .filter(Fee.student_id == student_id)
        .order_by(Fee.created_at.desc())
        .first()
    )
    if latest_fee is not None:
        status_str = (latest_fee.semester_fee_status or "").strip().lower()
        if status_str == "overdue" or latest_fee.due_amount > 0:
            points += 1
            factors.append(f"Fee status overdue (Status: {latest_fee.semester_fee_status}, Due: ${latest_fee.due_amount:.2f})")

    # 4. Map Total Points to Risk Level & Normalized Score
    if points >= 4:
        risk_level = "high"
        norm_score = 0.85
    elif points >= 2:
        risk_level = "medium"
        norm_score = 0.55
    else:
        risk_level = "low"
        norm_score = 0.15

    # Update Student table risk level
    student.risk_level = risk_level

    # Create RiskScore record
    risk_score_entry = RiskScore(
        student_id=student_id,
        score=norm_score,
        risk_level=risk_level,
        factors=json.dumps(factors),
    )
    db.add(risk_score_entry)
    db.commit()
    db.refresh(risk_score_entry)

    return risk_score_entry


def calculate_all_risks(db: Session) -> int:
    """Calculates risk scores for all students in the database."""
    students = db.query(Student).all()
    count = 0
    for student in students:
        calculate_risk(student.id, db)
        count += 1
    return count
