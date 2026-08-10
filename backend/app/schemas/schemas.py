"""
schemas.py — Pydantic V2 request/response models

These define the *shape* of JSON going in and out of the API.
They're separate from the SQLAlchemy models (which define DB table shape).

Each CSV upload endpoint gets its own distinct Row schema matching the
real table columns, so the shape is realistic when you fill in logic later.
"""

from datetime import date, datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field


# ═══════════════════════════════════════════════════════════
#  Auth
# ═══════════════════════════════════════════════════════════

class LoginRequest(BaseModel):
    """Credentials sent from the React login form."""
    email: str
    password: str


class UserOut(BaseModel):
    """User info returned by /auth/me."""
    id: str
    email: str
    role: str  # "teacher" or "admin"


# ═══════════════════════════════════════════════════════════
#  Students
# ═══════════════════════════════════════════════════════════

class StudentCreate(BaseModel):
    name: str
    enrollment_no: str
    email: Optional[str] = None
    department: Optional[str] = None
    semester: Optional[int] = None


class StudentUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    department: Optional[str] = None
    semester: Optional[int] = None
    risk_level: Optional[str] = None


class StudentOut(BaseModel):
    id: UUID
    name: str
    enrollment_no: str
    email: Optional[str]
    department: Optional[str]
    semester: Optional[int]
    risk_level: str
    created_at: datetime

    model_config = {"from_attributes": True}


# ═══════════════════════════════════════════════════════════
#  Attendance — CSV upload + response
# ═══════════════════════════════════════════════════════════

class AttendanceRow(BaseModel):
    """
    Shape of ONE ROW in an attendance CSV upload.
    Columns the CSV must have: student_id, date, status, period
    """
    student_id: UUID
    date: date
    status: str = Field(..., description="present / absent / late")
    period: Optional[str] = Field(None, description="e.g. '1st period', 'Lab 2'")


class AttendanceOut(BaseModel):
    id: UUID
    student_id: UUID
    date: date
    status: str
    period: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}


# ═══════════════════════════════════════════════════════════
#  Marks — CSV upload + response
# ═══════════════════════════════════════════════════════════

class MarkRow(BaseModel):
    """
    Shape of ONE ROW in a marks CSV upload.
    Columns: student_id, subject, exam_type, max_marks, marks_obtained, date
    """
    student_id: UUID
    subject: str
    exam_type: str = Field(..., description="midterm / final / quiz / assignment")
    max_marks: int
    marks_obtained: int
    date: Optional[date] = None


class MarkOut(BaseModel):
    id: UUID
    student_id: UUID
    subject: str
    exam_type: str
    max_marks: int
    marks_obtained: int
    date: Optional[date]
    created_at: datetime

    model_config = {"from_attributes": True}


# ═══════════════════════════════════════════════════════════
#  Fees — CSV upload + response
# ═══════════════════════════════════════════════════════════

class FeeRow(BaseModel):
    """
    Shape of ONE ROW in a fees CSV upload.
    Columns: student_id, fee_type, amount_due, amount_paid, due_date, paid_date
    """
    student_id: UUID
    fee_type: str = Field(..., description="tuition / hostel / exam")
    amount_due: float
    amount_paid: float = 0.0
    due_date: date
    paid_date: Optional[date] = None


class FeeOut(BaseModel):
    id: UUID
    student_id: UUID
    fee_type: str
    amount_due: float
    amount_paid: float
    due_date: date
    paid_date: Optional[date]
    created_at: datetime

    model_config = {"from_attributes": True}


# ═══════════════════════════════════════════════════════════
#  Risk Scores
# ═══════════════════════════════════════════════════════════

class RiskScoreOut(BaseModel):
    id: UUID
    student_id: UUID
    score: float = Field(..., description="0.0–1.0 dropout probability")
    risk_level: str
    factors: Optional[str] = Field(None, description="JSON string of contributing factors")
    calculated_at: datetime

    model_config = {"from_attributes": True}


# ═══════════════════════════════════════════════════════════
#  Interventions
# ═══════════════════════════════════════════════════════════

class InterventionCreate(BaseModel):
    """Payload to log a new intervention."""
    student_id: UUID
    type: str = Field(..., description="counseling / parent_meeting / academic_support")
    description: Optional[str] = None
    scheduled_date: Optional[date] = None


class InterventionOut(BaseModel):
    id: UUID
    student_id: UUID
    teacher_id: str
    type: str
    description: Optional[str]
    scheduled_date: Optional[date]
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}


# ═══════════════════════════════════════════════════════════
#  Alerts
# ═══════════════════════════════════════════════════════════

class AlertCreate(BaseModel):
    """Payload to trigger a new alert."""
    student_id: UUID
    alert_type: str = Field(..., description="risk_spike / absent_streak / fee_overdue")
    message: str
    severity: str = Field(..., description="info / warning / critical")


class AlertOut(BaseModel):
    id: UUID
    student_id: UUID
    alert_type: str
    message: str
    severity: str
    is_read: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# ═══════════════════════════════════════════════════════════
#  Generic responses
# ═══════════════════════════════════════════════════════════

class MessageResponse(BaseModel):
    """Simple message response for operations like CSV upload."""
    message: str
    count: Optional[int] = None  # e.g. number of rows imported
