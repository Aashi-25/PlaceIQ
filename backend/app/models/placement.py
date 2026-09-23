"""Placement entities; legacy student UUIDs and support records are retained."""
import uuid
from sqlalchemy import Column, String, Integer, Float, Boolean, Date, DateTime, ForeignKey, ForeignKeyConstraint, JSON, UniqueConstraint, CheckConstraint, func
from sqlalchemy.dialects.postgresql import UUID
from app.db import Base


class Profile(Base):
    __tablename__ = "profiles"
    id = Column(UUID(as_uuid=True), primary_key=True)
    email = Column(String(200))
    role = Column(String(30), nullable=False, default="STUDENT")
    student_id = Column(UUID(as_uuid=True), ForeignKey("students.id"), unique=True)
    __table_args__ = (CheckConstraint("role IN ('STUDENT','TPC_COORDINATOR','MENTOR','ADMIN')"),)


class Company(Base):
    __tablename__ = "companies"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    company_name = Column(String(200), nullable=False)
    role_name = Column(String(200), nullable=False)
    company_track = Column(String(20), nullable=False)
    normalized_key = Column(String(450), nullable=False, unique=True)
    created_at = Column(DateTime, server_default=func.now())
    __table_args__ = (CheckConstraint("company_track IN ('SERVICE','PRODUCT')"),)


class CompanyCriteria(Base):
    __tablename__ = "company_criteria"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    company_id = Column(UUID(as_uuid=True), ForeignKey("companies.id"), unique=True, nullable=False)
    min_cgpa = Column(Float, nullable=False)
    min_10th = Column(Float, nullable=False)
    min_12th = Column(Float, nullable=False)
    max_active_backlogs = Column(Integer, nullable=False)
    branches = Column(JSON, nullable=False, default=list)
    batches = Column(JSON, nullable=False, default=list)
    additional_criteria = Column(JSON, nullable=False, default=dict)
    __table_args__ = (
        CheckConstraint("min_cgpa BETWEEN 0 AND 10"),
        CheckConstraint("min_10th BETWEEN 0 AND 100"),
        CheckConstraint("min_12th BETWEEN 0 AND 100"),
        CheckConstraint("max_active_backlogs >= 0"),
    )


class CompanyVisit(Base):
    __tablename__ = "company_visits"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    company_id = Column(UUID(as_uuid=True), ForeignKey("companies.id"), nullable=False)
    visit_date = Column(Date, nullable=False)
    academic_year = Column(String(20), nullable=False)
    criteria_snapshot = Column(JSON, nullable=False)
    __table_args__ = (UniqueConstraint("company_id", "visit_date"), UniqueConstraint("id", "company_id"))


class RecruitmentRoundResult(Base):
    __tablename__ = "recruitment_round_results"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    student_id = Column(UUID(as_uuid=True), ForeignKey("students.id"), nullable=False, index=True)
    company_id = Column(UUID(as_uuid=True), ForeignKey("companies.id"), nullable=False)
    visit_id = Column(UUID(as_uuid=True), ForeignKey("company_visits.id"), nullable=False)
    round_name = Column(String(100), nullable=False)
    round_order = Column(Integer, nullable=False)
    appeared = Column(Boolean, nullable=False)
    status = Column(String(20), nullable=False)
    raw_status = Column(String(100), nullable=False)
    created_at = Column(DateTime, server_default=func.now())
    __table_args__ = (
        UniqueConstraint("student_id", "visit_id", "round_order"),
        ForeignKeyConstraint(["visit_id", "company_id"], ["company_visits.id", "company_visits.company_id"]),
        CheckConstraint("round_order > 0"),
        CheckConstraint("status IN ('CLEARED','NOT_CLEARED','ABSENT','PENDING')"),
        CheckConstraint("(status = 'ABSENT' AND appeared = false) OR (status <> 'ABSENT' AND appeared = true)"),
    )


class ImportRun(Base):
    __tablename__ = "placement_imports"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(String(100), nullable=False)
    data_type = Column(String(40), nullable=False)
    report = Column(JSON, nullable=False)
    created_at = Column(DateTime, server_default=func.now())
