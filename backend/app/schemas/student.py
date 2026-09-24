"""Pydantic schemas for student-owned skill evidence."""
from datetime import date, datetime
from typing import Literal
from pydantic import BaseModel, Field, ConfigDict


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


# ── Developer profile (platform handles only — stats come from sync) ──

class DeveloperProfileUpdate(StrictModel):
    leetcode_username: str | None = Field(None, max_length=100)
    codeforces_handle: str | None = Field(None, max_length=100)
    codechef_username: str | None = Field(None, max_length=100)
    github_username: str | None = Field(None, max_length=100)
    portfolio_url: str | None = Field(None, max_length=500)


class DeveloperProfileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    student_id: str
    # LeetCode
    leetcode_username: str | None = None
    leetcode_total_solved: int | None = None
    leetcode_easy: int | None = None
    leetcode_medium: int | None = None
    leetcode_hard: int | None = None
    leetcode_contest_rating: float | None = None
    leetcode_contests: int | None = None
    # Codeforces
    codeforces_handle: str | None = None
    codeforces_rating: int | None = None
    codeforces_max_rating: int | None = None
    codeforces_rank: str | None = None
    codeforces_max_rank: str | None = None
    codeforces_contests: int | None = None
    # CodeChef
    codechef_username: str | None = None
    codechef_rating: int | None = None
    codechef_highest_rating: int | None = None
    codechef_stars: str | None = None
    codechef_contests: int | None = None
    # GitHub
    github_username: str | None = None
    github_public_repos: int | None = None
    github_followers: int | None = None
    github_contributions_signal: float | None = None
    # Other
    portfolio_url: str | None = None
    last_synced_at: datetime | None = None


# ── Projects ──

class ProjectCreate(StrictModel):
    title: str = Field(min_length=1, max_length=300)
    description: str | None = Field(None, max_length=5000)
    github_url: str | None = Field(None, max_length=500)
    live_url: str | None = Field(None, max_length=500)
    tech_stack: list[str] = Field(default_factory=list)
    project_type: Literal[
        "FULL_STACK", "BACKEND", "FRONTEND", "ML", "AI", "MOBILE", "SYSTEMS", "OTHER"
    ] = "OTHER"


class ProjectUpdate(ProjectCreate):
    pass


class ProjectOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    student_id: str
    title: str
    description: str | None = None
    github_url: str | None = None
    live_url: str | None = None
    tech_stack: list[str] = []
    project_type: str = "OTHER"
    complexity_score: float | None = None
    verified: bool = False
    verification_source: str | None = None
    created_at: datetime | None = None


# ── Internships ──

class InternshipCreate(StrictModel):
    company_name: str = Field(min_length=1, max_length=300)
    role: str = Field(min_length=1, max_length=300)
    start_date: date | None = None
    end_date: date | None = None
    duration_months: float | None = Field(None, ge=0, le=60)
    description: str | None = Field(None, max_length=5000)
    tech_stack: list[str] = Field(default_factory=list)


class InternshipUpdate(InternshipCreate):
    pass


class InternshipOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    student_id: str
    company_name: str
    role: str
    start_date: date | None = None
    end_date: date | None = None
    duration_months: float | None = None
    description: str | None = None
    tech_stack: list[str] = []
    verification_status: str = "UNVERIFIED"
    created_at: datetime | None = None
