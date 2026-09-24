from datetime import date
from typing import Literal
from pydantic import BaseModel, Field, ConfigDict, field_validator


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False, str_strip_whitespace=True)


class StudentMaster(StrictModel):
    roll_no: str = Field(min_length=1, max_length=100)
    name: str = Field(min_length=1, max_length=200)
    branch: str = Field(min_length=1, max_length=100)
    batch: int = Field(ge=1900, le=2200)
    cgpa: float = Field(ge=0, le=10)
    marks_10: float = Field(ge=0, le=100)
    marks_12: float = Field(ge=0, le=100)
    active_backlogs: int = Field(ge=0, le=100)


class CriteriaInput(StrictModel):
    company_name: str = Field(min_length=1, max_length=200)
    role_name: str = Field(min_length=1, max_length=200)
    company_track: Literal["SERVICE", "PRODUCT"]
    min_cgpa: float = Field(ge=0, le=10)
    min_10th: float = Field(ge=0, le=100)
    min_12th: float = Field(ge=0, le=100)
    max_active_backlogs: int = Field(ge=0, le=100)
    branches: list[str] = Field(default_factory=list)
    batches: list[int] = Field(default_factory=list)
    additional_criteria: dict = Field(default_factory=dict)

    @field_validator("branches")
    @classmethod
    def clean_branches(cls, values):
        return sorted(set(v.strip().upper() for v in values if v.strip()))


class VisitInput(StrictModel):
    company_name: str
    role_name: str
    visit_date: date
    academic_year: str = Field(min_length=1, max_length=20)


class RoundInput(StrictModel):
    roll_no: str = Field(min_length=1, max_length=100)
    company_name: str
    role_name: str
    visit_date: date
    round_name: str = Field(min_length=1, max_length=100)
    round_order: int = Field(ge=1)
    appeared: bool
    status: Literal["CLEARED", "NOT_CLEARED", "ABSENT", "PENDING"]


READINESS_ACTION_TYPES = Literal[
    "APTITUDE_REMEDIATION",
    "DSA_PRACTICE",
    "MOCK_INTERVIEW",
    "PROJECT_REVIEW",
    "BACKLOG_CLEARANCE",
    "COMPANY_TARGETING",
    "OFF_CAMPUS_ROUTE",
    "CS_FUNDAMENTALS_REVISION",
    "aptitude",
    "coding",
    "backlog",
    "mock_interview",
    "project_mentoring",
    "company_targeting",
    "off_campus",
]


class ActionInput(StrictModel):
    student_ids: list[str] = Field(min_length=1, max_length=500)
    type: READINESS_ACTION_TYPES
    description: str = Field(min_length=1, max_length=5000)
    scheduled_date: date | None = None


class ProfileUpdate(StrictModel):
    role: Literal["STUDENT", "TPC_COORDINATOR", "MENTOR", "ADMIN"]
    student_id: str | None = None


class ProjectVerificationInput(StrictModel):
    status: Literal["UNVERIFIED", "AUTO_VERIFIED", "TPC_VERIFIED", "REJECTED"]
    note: str | None = Field(default=None, max_length=1000)
    complexity_score: float | None = Field(default=None, ge=0, le=100)


class InternshipVerificationInput(StrictModel):
    status: Literal["UNVERIFIED", "VERIFIED", "REJECTED"]
    note: str | None = Field(default=None, max_length=1000)


class SkillAssessmentInput(StrictModel):
    roll_no: str = Field(min_length=1, max_length=100)
    dsa_score: float | None = Field(default=None, ge=0, le=100)
    dbms_score: float | None = Field(default=None, ge=0, le=100)
    os_score: float | None = Field(default=None, ge=0, le=100)
    cn_score: float | None = Field(default=None, ge=0, le=100)
    oop_score: float | None = Field(default=None, ge=0, le=100)
    system_design_score: float | None = Field(default=None, ge=0, le=100)
    aptitude_score: float | None = Field(default=None, ge=0, le=100)
    reasoning_score: float | None = Field(default=None, ge=0, le=100)
    assessment_source: str = Field(default="INSTITUTIONAL_ASSESSMENT", max_length=100)
    assessed_at: date | None = None

