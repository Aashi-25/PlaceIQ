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
#  Attendance — CSV upload + response
# ═══════════════════════════════════════════════════════════

class AttendanceRow(BaseModel):
    """
    Shape of ONE ROW in an attendance CSV upload.
    Columns: student_id, month, attendance_percent
    """
    student_id: str
    month: str
    attendance_percent: float = Field(..., description="Percentage between 0 and 100")


class AttendanceOut(BaseModel):
    id: UUID
    student_id: UUID
    month: str
    attendance_percent: float
    created_at: datetime

    model_config = {"from_attributes": True}


# ═══════════════════════════════════════════════════════════
#  Marks — CSV upload + response
# ═══════════════════════════════════════════════════════════

class MarkRow(BaseModel):
    """
    Shape of ONE ROW in a marks CSV upload.
    Columns: student_id, exam_type, subject, marks_obtained, max_marks
    """
    student_id: str
    exam_type: str
    subject: str
    marks_obtained: float
    max_marks: float


class MarkOut(BaseModel):
    id: UUID
    student_id: UUID
    subject: str
    exam_type: str
    max_marks: float
    marks_obtained: float
    date: Optional[date] = None
    created_at: datetime

    model_config = {"from_attributes": True}


# ═══════════════════════════════════════════════════════════
#  Fees — CSV upload + response
# ═══════════════════════════════════════════════════════════

class FeeRow(BaseModel):
    """
    Shape of ONE ROW in a fees CSV upload.
    Columns: student_id, semester_fee_status, due_amount
    """
    student_id: str
    semester_fee_status: str = Field(..., description="Paid / Overdue / Pending")
    due_amount: float = 0.0


class FeeOut(BaseModel):
    id: UUID
    student_id: UUID
    semester_fee_status: str
    due_amount: float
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
#  Validation Ground Truth
# ═══════════════════════════════════════════════════════════

class ValidationLabelRow(BaseModel):
    student_id: str
    actual_outcome: str = Field(..., description="Dropout / Enrolled / Graduate")


# ═══════════════════════════════════════════════════════════
#  Generic responses
# ═══════════════════════════════════════════════════════════

class MessageResponse(BaseModel):
    """Simple message response for operations like CSV upload."""
    message: str
    count: Optional[int] = None  # e.g. number of rows imported


class UploadResultResponse(BaseModel):
    """Detailed response for CSV ingestion with row counts & feedback."""
    message: str
    rows_received: int
    rows_accepted: int
    rows_rejected: int
    rejected_reasons: list[dict] = []
    preview: list[dict] = []

