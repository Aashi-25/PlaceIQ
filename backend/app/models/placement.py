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
    source_type = Column(String(30), nullable=False, default="INSTITUTIONAL")
    created_at = Column(DateTime, server_default=func.now())
    __table_args__ = (
        UniqueConstraint("student_id", "visit_id", "round_order"),
        ForeignKeyConstraint(["visit_id", "company_id"], ["company_visits.id", "company_visits.company_id"]),
        CheckConstraint("round_order > 0"),
        CheckConstraint("status IN ('CLEARED','NOT_CLEARED','ABSENT','PENDING')"),
        CheckConstraint("(status = 'ABSENT' AND appeared = false) OR (status <> 'ABSENT' AND appeared = true)"),
        CheckConstraint("source_type IN ('INSTITUTIONAL','SYNTHETIC_DEMO')"),
    )


class ImportRun(Base):
    __tablename__ = "placement_imports"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(String(100), nullable=False)
    data_type = Column(String(40), nullable=False)
    report = Column(JSON, nullable=False)
    created_at = Column(DateTime, server_default=func.now())


class StudentDeveloperProfile(Base):
    __tablename__ = "student_developer_profiles"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    student_id = Column(UUID(as_uuid=True), ForeignKey("students.id"), unique=True, nullable=False)
    # LeetCode
    leetcode_username = Column(String(100))
    leetcode_total_solved = Column(Integer)
    leetcode_easy = Column(Integer)
    leetcode_medium = Column(Integer)
    leetcode_hard = Column(Integer)
    leetcode_contest_rating = Column(Float)
    leetcode_contests = Column(Integer)
    # Codeforces
    codeforces_handle = Column(String(100))
    codeforces_rating = Column(Integer)
    codeforces_max_rating = Column(Integer)
    codeforces_rank = Column(String(50))
    codeforces_max_rank = Column(String(50))
    codeforces_contests = Column(Integer)
    codeforces_solved_count = Column(Integer)
    # CodeChef
    codechef_username = Column(String(100))
    codechef_rating = Column(Integer)
    codechef_highest_rating = Column(Integer)
    codechef_stars = Column(String(10))
    codechef_contests = Column(Integer)
    # GitHub
    github_username = Column(String(100))
    github_public_repos = Column(Integer)
    github_followers = Column(Integer)
    github_contributions_signal = Column(Float)
    # Portfolio
    portfolio_url = Column(String(500))
    # Snapshots & cache status
    sync_status = Column(JSON, default=dict)
    raw_snapshot = Column(JSON, default=dict)
    # Timestamps
    last_synced_at = Column(DateTime)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())


class StudentProject(Base):
    __tablename__ = "student_projects"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    student_id = Column(UUID(as_uuid=True), ForeignKey("students.id"), nullable=False, index=True)
    title = Column(String(300), nullable=False)
    description = Column(String(5000))
    github_url = Column(String(500))
    live_url = Column(String(500))
    tech_stack = Column(JSON, nullable=False, default=list)
    project_type = Column(String(30), nullable=False, default="OTHER")
    complexity_score = Column(Float)
    verified = Column(Boolean, nullable=False, default=False)
    verification_source = Column(String(50))
    verification_status = Column(String(20), nullable=False, default="UNVERIFIED")
    verified_by = Column(String(100))
    verified_at = Column(DateTime)
    verification_note = Column(String(1000))
    created_at = Column(DateTime, server_default=func.now())
    __table_args__ = (
        CheckConstraint("project_type IN ('FULL_STACK','BACKEND','FRONTEND','ML','AI','MOBILE','SYSTEMS','OTHER')"),
        CheckConstraint("verification_status IN ('UNVERIFIED','AUTO_VERIFIED','TPC_VERIFIED','REJECTED')"),
    )


class StudentInternship(Base):
    __tablename__ = "student_internships"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    student_id = Column(UUID(as_uuid=True), ForeignKey("students.id"), nullable=False, index=True)
    company_name = Column(String(300), nullable=False)
    role = Column(String(300), nullable=False)
    start_date = Column(Date)
    end_date = Column(Date)
    duration_months = Column(Float)
    description = Column(String(5000))
    tech_stack = Column(JSON, nullable=False, default=list)
    verification_status = Column(String(20), nullable=False, default="UNVERIFIED")
    verified_by = Column(String(100))
    verified_at = Column(DateTime)
    verification_note = Column(String(1000))
    created_at = Column(DateTime, server_default=func.now())
    __table_args__ = (
        CheckConstraint("verification_status IN ('UNVERIFIED','VERIFIED','REJECTED')"),
    )


class StudentSkillAssessment(Base):
    __tablename__ = "student_skill_assessments"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    student_id = Column(UUID(as_uuid=True), ForeignKey("students.id"), nullable=False, index=True)
    dsa_score = Column(Float)
    dbms_score = Column(Float)
    os_score = Column(Float)
    cn_score = Column(Float)
    oop_score = Column(Float)
    system_design_score = Column(Float)
    aptitude_score = Column(Float)
    reasoning_score = Column(Float)
    assessment_source = Column(String(100))
    assessed_at = Column(DateTime)
    created_at = Column(DateTime, server_default=func.now())


class StudentPlatformSnapshot(Base):
    __tablename__ = "student_platform_snapshots"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    student_id = Column(UUID(as_uuid=True), ForeignKey("students.id"), nullable=False, index=True)
    platform = Column(String(50), nullable=False)
    captured_at = Column(DateTime, nullable=False)
    normalized_score = Column(Float)
    raw_snapshot = Column(JSON, default=dict)
    sync_source = Column(String(50))
    created_at = Column(DateTime, server_default=func.now())

