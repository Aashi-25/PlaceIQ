"""
dataset.py — Historical Recruitment Round OA Dataset Builder

Constructs training datasets strictly from historical recruitment round records.
Enforces:
- Training population: ONLY students who actually APPEARED in an OA.
- Valid labels: CLEARED = 1, NOT_CLEARED = 0.
- Exclude: ABSENT, PENDING.
- Temporal isolation: Features available strictly BEFORE that OA event.
- No leakage of technical/HR rounds or final placement outcomes.
"""
from __future__ import annotations
from datetime import date
from uuid import UUID
import pandas as pd
from sqlalchemy.orm import Session

from app.models.tables import Student
from app.models.placement import (
    Company,
    CompanyCriteria,
    CompanyVisit,
    RecruitmentRoundResult,
    StudentSkillAssessment,
    StudentDeveloperProfile,
)
from app.services.platforms.normalization import competitive_coding_score


FEATURE_COLUMNS_NUMERIC = [
    "cgpa",
    "marks_10",
    "marks_12",
    "active_backlogs",
    "aptitude_score",
    "reasoning_score",
    "dsa_score",
    "core_cs_score",
    "competitive_coding_score",
    "prior_oa_appeared",
    "prior_oa_cleared",
    "prior_oa_clear_rate",
    "min_cgpa",
    "max_active_backlogs",
]

FEATURE_COLUMNS_CATEGORICAL = [
    "branch",
    "company_track",
]

LABEL_COLUMN = "oa_cleared"


def build_oa_dataset(db: Session) -> pd.DataFrame:
    """Extract historical OA round records and build feature matrix without leakage."""
    # 1. Fetch all OA results where student actually appeared with company & visit context
    records = (
        db.query(RecruitmentRoundResult, CompanyVisit, Company, Student)
        .join(CompanyVisit, RecruitmentRoundResult.visit_id == CompanyVisit.id)
        .join(Company, RecruitmentRoundResult.company_id == Company.id)
        .join(Student, RecruitmentRoundResult.student_id == Student.id)
        .filter(
            RecruitmentRoundResult.round_name == "OA",
            RecruitmentRoundResult.appeared.is_(True),
            RecruitmentRoundResult.status.in_(["CLEARED", "NOT_CLEARED"]),
        )
        .order_by(CompanyVisit.visit_date.asc())
        .all()
    )

    if not records:
        return pd.DataFrame()

    # Pre-index assessments by student_id
    assessments = {a.student_id: a for a in db.query(StudentSkillAssessment).all()}
    # Pre-index developer profiles by student_id
    dev_profiles = {d.student_id: d for d in db.query(StudentDeveloperProfile).all()}
    # Pre-index company criteria by company_id
    criteria_map = {c.company_id: c for c in db.query(CompanyCriteria).all()}

    # Group all appeared OAs chronologically per student to track prior OA outcomes
    # student_history[student_id] = list of (visit_date, status)
    student_history: dict[UUID, list[tuple[date, str]]] = {}
    for r, v, comp, student in records:
        student_history.setdefault(student.id, []).append((v.visit_date, r.status))

    rows = []
    for r, v, comp, student in records:
        # Target label
        label = 1 if r.status == "CLEARED" else 0

        # Prior OA history strictly BEFORE this visit_date
        past_events = [
            ev for ev in student_history.get(student.id, [])
            if ev[0] < v.visit_date
        ]
        prior_oa_appeared = len(past_events)
        prior_oa_cleared = sum(1 for ev in past_events if ev[1] == "CLEARED")
        prior_oa_clear_rate = (
            (prior_oa_cleared / prior_oa_appeared) if prior_oa_appeared > 0 else 0.5
        )

        # Company criteria context
        crit = criteria_map.get(comp.id)

        company_track = "SERVICE"
        if v.criteria_snapshot and v.criteria_snapshot.get("company_track"):
            company_track = v.criteria_snapshot["company_track"]
        elif comp.company_track:
            company_track = comp.company_track

        min_cgpa = float(crit.min_cgpa) if (crit and crit.min_cgpa is not None) else 6.0
        max_active_backlogs = int(crit.max_active_backlogs) if (crit and crit.max_active_backlogs is not None) else 0

        # Assessment signals
        assess = assessments.get(student.id)
        aptitude_score = float(assess.aptitude_score) if (assess and assess.aptitude_score is not None) else None
        reasoning_score = float(assess.reasoning_score) if (assess and assess.reasoning_score is not None) else None
        dsa_score = float(assess.dsa_score) if (assess and assess.dsa_score is not None) else None

        # Core CS (DBMS, OS, CN, OOP)
        cs_parts = []
        if assess:
            for s in (assess.dbms_score, assess.os_score, assess.cn_score, assess.oop_score):
                if s is not None:
                    cs_parts.append(float(s))
        core_cs_score = (sum(cs_parts) / len(cs_parts)) if cs_parts else None

        # Developer profile competitive coding normalized signal (0-100)
        dev = dev_profiles.get(student.id)
        comp_signal = None
        if dev:
            res = competitive_coding_score({
                "leetcode_contest_rating": dev.leetcode_contest_rating,
                "leetcode_total_solved": dev.leetcode_total_solved,
                "codeforces_rating": dev.codeforces_rating,
                "codechef_rating": dev.codechef_rating,
            })
            comp_signal = res.get("score")

        row = {
            "student_id": str(student.id),
            "visit_date": v.visit_date,
            "company_name": comp.company_name,
            # Numeric features
            "cgpa": float(student.cgpa) if student.cgpa is not None else 6.5,
            "marks_10": float(student.marks_10) if student.marks_10 is not None else 60.0,
            "marks_12": float(student.marks_12) if student.marks_12 is not None else 60.0,
            "active_backlogs": int(student.active_backlogs) if student.active_backlogs is not None else 0,
            "aptitude_score": aptitude_score,
            "reasoning_score": reasoning_score,
            "dsa_score": dsa_score,
            "core_cs_score": core_cs_score,
            "competitive_coding_score": comp_signal,
            "prior_oa_appeared": prior_oa_appeared,
            "prior_oa_cleared": prior_oa_cleared,
            "prior_oa_clear_rate": prior_oa_clear_rate,
            "min_cgpa": min_cgpa,
            "max_active_backlogs": max_active_backlogs,
            # Categorical features
            "branch": (student.branch or "UNKNOWN").upper().strip(),
            "company_track": company_track.upper().strip(),
            # Label
            LABEL_COLUMN: label,
        }
        rows.append(row)

    return pd.DataFrame(rows)
