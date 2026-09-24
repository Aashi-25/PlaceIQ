"""
tables.py — SQLAlchemy ORM models for all 10 core entities

All tables use UUID primary keys to match Supabase's auth.users.id format.
Foreign keys reference students.id so you can JOIN any entity back to a student.

These models define the *shape* of the database tables.  When you're ready
to actually create them in Supabase's Postgres, you can either:
  1. Use Alembic migrations (recommended for real projects), or
  2. Call Base.metadata.create_all(engine) once during development
"""

import uuid
from datetime import date, datetime

from sqlalchemy import (
    Column, String, Integer, Float, Text, Boolean,
    Date, DateTime, ForeignKey, Enum,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.db import Base


# ── Students ──────────────────────────────────────────────
class Student(Base):
    __tablename__ = "students"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(200), nullable=False)
    enrollment_no = Column(String(50), unique=True, nullable=True)
    hashed_roll_no = Column(String(64), unique=True, nullable=True)
    branch = Column(String(100), nullable=True)
    batch = Column(Integer, nullable=True)
    cgpa = Column(Float, nullable=True)
    marks_10 = Column(Float, nullable=True)
    marks_12 = Column(Float, nullable=True)
    active_backlogs = Column(Integer, nullable=True)
    email = Column(String(200), unique=True, nullable=True)
    department = Column(String(100), nullable=True)
    semester = Column(Integer, nullable=True)
    risk_level = Column(
        String(10), default="low",
        comment="Current risk level: low / medium / high"
    )
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    # Relationships — lazy-loaded by default
    attendances = relationship("Attendance", back_populates="student")
    marks = relationship("Mark", back_populates="student")
    fees = relationship("Fee", back_populates="student")
    behavior_incidents = relationship("BehaviorIncident", back_populates="student")
    teacher_remarks = relationship("TeacherRemark", back_populates="student")
    risk_scores = relationship("RiskScore", back_populates="student")
    interventions = relationship("Intervention", back_populates="student")
    alerts = relationship("Alert", back_populates="student")


# ── Attendance ────────────────────────────────────────────
class Attendance(Base):
    __tablename__ = "attendance"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    student_id = Column(UUID(as_uuid=True), ForeignKey("students.id"), nullable=False)
    month = Column(String(20), nullable=False)
    attendance_percent = Column(Float, nullable=False)
    created_at = Column(DateTime, server_default=func.now())

    student = relationship("Student", back_populates="attendances")


# ── Marks ─────────────────────────────────────────────────
class Mark(Base):
    __tablename__ = "marks"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    student_id = Column(UUID(as_uuid=True), ForeignKey("students.id"), nullable=False)
    subject = Column(String(100), nullable=False)
    exam_type = Column(
        String(50), nullable=False,
        comment="e.g. 'midterm', 'final', 'quiz', 'assignment'"
    )
    max_marks = Column(Float, nullable=False)
    marks_obtained = Column(Float, nullable=False)
    date = Column(Date, nullable=True)
    created_at = Column(DateTime, server_default=func.now())

    student = relationship("Student", back_populates="marks")


# ── Fees ──────────────────────────────────────────────────
class Fee(Base):
    __tablename__ = "fees"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    student_id = Column(UUID(as_uuid=True), ForeignKey("students.id"), nullable=False)
    semester_fee_status = Column(String(50), nullable=False, comment="Paid / Overdue / Pending")
    due_amount = Column(Float, nullable=False, default=0.0)
    created_at = Column(DateTime, server_default=func.now())

    student = relationship("Student", back_populates="fees")


# ── Validation Labels (Ground Truth) ─────────────────────
class ValidationLabel(Base):
    __tablename__ = "validation_labels"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    student_id = Column(String(50), nullable=False, unique=True, comment="Matches student enrollment_no")
    actual_outcome = Column(String(50), nullable=False, comment="Dropout / Enrolled / Graduate")
    created_at = Column(DateTime, server_default=func.now())



# ── Behavior Incidents ────────────────────────────────────
class BehaviorIncident(Base):
    __tablename__ = "behavior_incidents"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    student_id = Column(UUID(as_uuid=True), ForeignKey("students.id"), nullable=False)
    incident_type = Column(String(100), nullable=False)
    description = Column(Text, nullable=True)
    severity = Column(String(20), nullable=False, comment="low / medium / high")
    date = Column(Date, nullable=False)
    reported_by = Column(String(200), nullable=True)
    created_at = Column(DateTime, server_default=func.now())

    student = relationship("Student", back_populates="behavior_incidents")


# ── Teacher Remarks ───────────────────────────────────────
class TeacherRemark(Base):
    __tablename__ = "teacher_remarks"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    student_id = Column(UUID(as_uuid=True), ForeignKey("students.id"), nullable=False)
    teacher_id = Column(String(100), nullable=False, comment="Supabase auth user id")
    remark = Column(Text, nullable=False)
    category = Column(String(50), nullable=True, comment="e.g. 'academic', 'behavioral', 'personal'")
    created_at = Column(DateTime, server_default=func.now())

    student = relationship("Student", back_populates="teacher_remarks")


# ── Risk Scores ───────────────────────────────────────────
class RiskScore(Base):
    __tablename__ = "risk_scores"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    student_id = Column(UUID(as_uuid=True), ForeignKey("students.id"), nullable=False)
    score = Column(Float, nullable=False, comment="0.0 – 1.0 probability of dropout")
    risk_level = Column(String(10), nullable=False, comment="low / medium / high")
    factors = Column(Text, nullable=True, comment="JSON string of contributing factors (future: SHAP values)")
    calculated_at = Column(DateTime, server_default=func.now())

    student = relationship("Student", back_populates="risk_scores")


# ── Interventions / Readiness Actions ──────────────────────
class Intervention(Base):
    __tablename__ = "interventions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    student_id = Column(UUID(as_uuid=True), ForeignKey("students.id"), nullable=False)
    teacher_id = Column(String(100), nullable=False, comment="Supabase auth user id / coordinator who logged this")
    type = Column(String(50), nullable=False, comment="Readiness action type e.g. APTITUDE_REMEDIATION, DSA_PRACTICE")
    description = Column(Text, nullable=True)
    scheduled_date = Column(Date, nullable=True)
    status = Column(String(20), default="planned", comment="planned / in_progress / completed / cancelled")
    created_at = Column(DateTime, server_default=func.now())

    student = relationship("Student", back_populates="interventions")


ReadinessAction = Intervention  # Domain-aligned alias for PlaceIQ readiness action plans


# ── Alerts ────────────────────────────────────────────────
class Alert(Base):
    __tablename__ = "alerts"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    student_id = Column(UUID(as_uuid=True), ForeignKey("students.id"), nullable=False)
    alert_type = Column(String(50), nullable=False, comment="e.g. 'risk_spike', 'absent_streak', 'fee_overdue'")
    message = Column(Text, nullable=False)
    severity = Column(String(20), nullable=False, comment="info / warning / critical")
    is_read = Column(Boolean, default=False)
    created_at = Column(DateTime, server_default=func.now())

    student = relationship("Student", back_populates="alerts")


# ── Audit Log ─────────────────────────────────────────────
class AuditLog(Base):
    __tablename__ = "audit_log"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(String(100), nullable=False, comment="Supabase auth user id")
    action = Column(String(100), nullable=False, comment="e.g. 'login', 'upload_csv', 'log_intervention'")
    entity_type = Column(String(50), nullable=True, comment="e.g. 'student', 'attendance'")
    entity_id = Column(String(100), nullable=True)
    details = Column(Text, nullable=True)
    created_at = Column(DateTime, server_default=func.now())
