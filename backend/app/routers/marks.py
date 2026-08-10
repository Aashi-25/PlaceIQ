"""
marks.py — Marks CSV upload + list endpoints

Same pattern as attendance.py but with MarkRow schema columns.
"""

from fastapi import APIRouter, Depends, UploadFile, File

from app.auth import get_current_user
from app.schemas.schemas import MarkOut, MessageResponse

router = APIRouter(prefix="/marks", tags=["Marks"])


@router.post("/upload", response_model=MessageResponse)
async def upload_marks_csv(
    file: UploadFile = File(..., description="CSV with columns: student_id, subject, exam_type, max_marks, marks_obtained, date"),
    user: dict = Depends(get_current_user),
):
    """
    Upload a CSV of marks/grades.

    Expected CSV columns (matching MarkRow schema):
      student_id     — UUID of the student
      subject        — e.g. 'Mathematics', 'Physics'
      exam_type      — midterm / final / quiz / assignment
      max_marks      — integer, e.g. 100
      marks_obtained — integer, e.g. 72
      date           — optional, YYYY-MM-DD

    TODO:
      1. Parse CSV rows
      2. Validate against MarkRow schema
      3. Bulk insert into marks table
    """
    return MessageResponse(
        message=f"Marks CSV '{file.filename}' received (stub — not yet processed).",
        count=0,
    )


@router.get("/", response_model=list[MarkOut])
async def list_marks(
    student_id: str | None = None,
    user: dict = Depends(get_current_user),
):
    """
    List marks records, optionally filtered by student_id.

    TODO: Query DB with optional filters.
    """
    return []
