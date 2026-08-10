"""
interventions.py — Log + view intervention history

Interventions are actions a teacher takes in response to a risk alert:
  - counseling session
  - parent meeting
  - academic support referral
  - etc.

This is the "decision-support" part of the system — not just showing risk,
but tracking what was done about it.
"""

from uuid import UUID, uuid4
from datetime import datetime, date

from fastapi import APIRouter, Depends

from app.auth import get_current_user
from app.schemas.schemas import InterventionCreate, InterventionOut

router = APIRouter(prefix="/interventions", tags=["Interventions"])

# Dummy data
DUMMY_INTERVENTIONS = [
    InterventionOut(
        id=uuid4(), student_id=uuid4(), teacher_id="teacher-uuid-001",
        type="counseling", description="Discussed attendance issues and personal challenges.",
        scheduled_date=date(2024, 10, 15), status="completed",
        created_at=datetime.now(),
    ),
    InterventionOut(
        id=uuid4(), student_id=uuid4(), teacher_id="teacher-uuid-001",
        type="parent_meeting", description="Informed parents about declining marks.",
        scheduled_date=date(2024, 11, 2), status="planned",
        created_at=datetime.now(),
    ),
]


@router.post("/", response_model=InterventionOut, status_code=201)
async def log_intervention(
    intervention: InterventionCreate,
    user: dict = Depends(get_current_user),
):
    """
    Log a new intervention for a student.
    The teacher_id is automatically set from the authenticated user.

    TODO:
      1. Insert into interventions table with teacher_id = user["id"]
      2. Optionally create an audit_log entry
    """
    return InterventionOut(
        id=uuid4(),
        student_id=intervention.student_id,
        teacher_id=user["id"],
        type=intervention.type,
        description=intervention.description,
        scheduled_date=intervention.scheduled_date,
        status="planned",
        created_at=datetime.now(),
    )


@router.get("/", response_model=list[InterventionOut])
async def list_interventions(
    student_id: str | None = None,
    user: dict = Depends(get_current_user),
):
    """
    List intervention history, optionally filtered by student_id.

    TODO: Query DB with filters, support pagination.
    """
    return DUMMY_INTERVENTIONS
