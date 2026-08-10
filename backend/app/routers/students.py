"""
students.py — CRUD endpoints for the students table

This is the most important router because the Dashboard page lists students
with risk badges.  The GET /students endpoint returns dummy data for now
so the React frontend has something to render immediately.
"""

from uuid import UUID, uuid4
from datetime import datetime

from fastapi import APIRouter, Depends

from app.auth import get_current_user, require_role
from app.schemas.schemas import StudentCreate, StudentUpdate, StudentOut

router = APIRouter(prefix="/students", tags=["Students"])

# ── Dummy data for scaffolding ────────────────────────────
# This lets the React Dashboard render a real-looking table
# before you wire up the database.
DUMMY_STUDENTS = [
    StudentOut(
        id=uuid4(), name="Aarav Sharma", enrollment_no="EN2024001",
        email="aarav@college.edu", department="Computer Science",
        semester=3, risk_level="low", created_at=datetime.now(),
    ),
    StudentOut(
        id=uuid4(), name="Priya Patel", enrollment_no="EN2024002",
        email="priya@college.edu", department="Mechanical Engineering",
        semester=5, risk_level="high", created_at=datetime.now(),
    ),
    StudentOut(
        id=uuid4(), name="Rohan Gupta", enrollment_no="EN2024003",
        email="rohan@college.edu", department="Electrical Engineering",
        semester=2, risk_level="medium", created_at=datetime.now(),
    ),
    StudentOut(
        id=uuid4(), name="Ananya Desai", enrollment_no="EN2024004",
        email="ananya@college.edu", department="Computer Science",
        semester=4, risk_level="low", created_at=datetime.now(),
    ),
    StudentOut(
        id=uuid4(), name="Vikram Singh", enrollment_no="EN2024005",
        email="vikram@college.edu", department="Civil Engineering",
        semester=6, risk_level="high", created_at=datetime.now(),
    ),
]


@router.get("/", response_model=list[StudentOut])
async def list_students(user: dict = Depends(get_current_user)):
    """
    List all students.  Teachers see students in their department (future),
    admins see all.

    TODO: Query the DB with filters (department, semester, risk_level).
    """
    return DUMMY_STUDENTS


@router.get("/{student_id}", response_model=StudentOut)
async def get_student(student_id: UUID, user: dict = Depends(get_current_user)):
    """
    Get a single student by ID.

    TODO: Fetch from DB; raise 404 if not found.
    """
    # Return the first dummy student as a placeholder
    return DUMMY_STUDENTS[0]


@router.post("/", response_model=StudentOut, status_code=201)
async def create_student(
    student: StudentCreate,
    user: dict = Depends(require_role("admin")),
):
    """
    Create a new student record (admin only).

    TODO: Insert into DB and return the created record.
    """
    return StudentOut(
        id=uuid4(), name=student.name, enrollment_no=student.enrollment_no,
        email=student.email, department=student.department,
        semester=student.semester, risk_level="low", created_at=datetime.now(),
    )


@router.put("/{student_id}", response_model=StudentOut)
async def update_student(
    student_id: UUID,
    updates: StudentUpdate,
    user: dict = Depends(require_role("admin")),
):
    """
    Update a student's info (admin only).

    TODO: Fetch from DB, apply updates, save.
    """
    dummy = DUMMY_STUDENTS[0].model_copy()
    return dummy


@router.delete("/{student_id}", status_code=204)
async def delete_student(
    student_id: UUID,
    user: dict = Depends(require_role("admin")),
):
    """
    Delete a student record (admin only).

    TODO: Soft-delete or hard-delete from DB.
    """
    return None
