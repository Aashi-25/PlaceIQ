"""
attendance.py — Attendance CSV upload + list endpoints

The upload endpoint accepts a CSV file, validates rows against AttendanceRow
schema, and inserts them into the attendance table.  For now it's a stub
that just acknowledges the upload.
"""

from fastapi import APIRouter, Depends, UploadFile, File

from app.auth import get_current_user
from app.schemas.schemas import AttendanceOut, MessageResponse

router = APIRouter(prefix="/attendance", tags=["Attendance"])


@router.post("/upload", response_model=MessageResponse)
async def upload_attendance_csv(
    file: UploadFile = File(..., description="CSV with columns: student_id, date, status, period"),
    user: dict = Depends(get_current_user),
):
    """
    Upload a CSV of attendance records.

    Expected CSV columns (matching AttendanceRow schema):
      student_id  — UUID of the student
      date        — YYYY-MM-DD
      status      — present / absent / late
      period      — optional, e.g. '1st period'

    TODO:
      1. Read file with csv.DictReader or pandas
      2. Validate each row against AttendanceRow schema
      3. Bulk insert into attendance table
      4. Return count of inserted rows
    """
    return MessageResponse(
        message=f"Attendance CSV '{file.filename}' received (stub — not yet processed).",
        count=0,
    )


@router.get("/", response_model=list[AttendanceOut])
async def list_attendance(
    student_id: str | None = None,
    user: dict = Depends(get_current_user),
):
    """
    List attendance records, optionally filtered by student_id.

    TODO: Query DB with optional filters.
    """
    # Return empty list for now
    return []
