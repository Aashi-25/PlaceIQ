"""
fees.py — Fee CSV upload + list endpoints

Same pattern as attendance.py but with FeeRow schema columns.
"""

from fastapi import APIRouter, Depends, UploadFile, File

from app.auth import get_current_user
from app.schemas.schemas import FeeOut, MessageResponse

router = APIRouter(prefix="/fees", tags=["Fees"])


@router.post("/upload", response_model=MessageResponse)
async def upload_fees_csv(
    file: UploadFile = File(..., description="CSV with columns: student_id, fee_type, amount_due, amount_paid, due_date, paid_date"),
    user: dict = Depends(get_current_user),
):
    """
    Upload a CSV of fee records.

    Expected CSV columns (matching FeeRow schema):
      student_id  — UUID of the student
      fee_type    — tuition / hostel / exam
      amount_due  — float, e.g. 50000.00
      amount_paid — float, e.g. 25000.00
      due_date    — YYYY-MM-DD
      paid_date   — optional, YYYY-MM-DD (null if unpaid)

    TODO:
      1. Parse CSV rows
      2. Validate against FeeRow schema
      3. Bulk insert into fees table
    """
    return MessageResponse(
        message=f"Fees CSV '{file.filename}' received (stub — not yet processed).",
        count=0,
    )


@router.get("/", response_model=list[FeeOut])
async def list_fees(
    student_id: str | None = None,
    user: dict = Depends(get_current_user),
):
    """
    List fee records, optionally filtered by student_id.

    TODO: Query DB with optional filters.
    """
    return []
