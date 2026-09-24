"""
dataset.py — Historical Recruitment Round OA Dataset Builder

Constructs training datasets strictly from historical recruitment round records.
Enforces:
- Training population: ONLY students who actually APPEARED in an OA.
- Valid labels: CLEARED = 1, NOT_CLEARED = 0.
- Exclude: ABSENT, PENDING.
- Dataset Provenance: Strict separation between 'INSTITUTIONAL' and 'SYNTHETIC_DEMO'.
- Temporal isolation: Skill assessments strictly BEFORE or on the visit date (assessed_at <= visit_date).
- Removal of live developer profiles (competitive_coding_score) without timestamped snapshots.
- Company criteria: Uses CompanyVisit.criteria_snapshot first with quality fallback tracking.
- Preprocessing-ready missing values (np.nan, never arbitrary domain defaults).
- No leakage of technical/HR rounds or final placement outcomes.
"""
from __future__ import annotations
from datetime import date, datetime
from uuid import UUID
import numpy as np
import pandas as pd
from sqlalchemy.orm import Session

from app.models.tables import Student
from app.models.placement import (
    Company,
    CompanyCriteria,
    CompanyVisit,
    RecruitmentRoundResult,
    StudentSkillAssessment,
)


FEATURE_COLUMNS_NUMERIC = [
    "cgpa",
    "marks_10",
    "marks_12",
    "active_backlogs",
    "aptitude_score",
    "reasoning_score",
    "dsa_score",
    "core_cs_score",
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


def get_dataset_diagnostics(df: pd.DataFrame) -> dict:
    """Return data quality and provenance diagnostics for an assembled OA dataset."""
    if df.empty:
        return {
            "rows_total": 0,
            "rows_institutional": 0,
            "rows_synthetic": 0,
            "rows_with_pre_event_assessment": 0,
            "rows_with_historical_criteria": 0,
        }
    return {
        "rows_total": int(len(df)),
        "rows_institutional": int((df["source_type"] == "INSTITUTIONAL").sum()) if "source_type" in df.columns else 0,
        "rows_synthetic": int((df["source_type"] == "SYNTHETIC_DEMO").sum()) if "source_type" in df.columns else 0,
        "rows_with_pre_event_assessment": int(df["assessment_is_pre_event"].sum()) if "assessment_is_pre_event" in df.columns else 0,
        "rows_with_historical_criteria": int(df["criteria_snapshot_available"].sum()) if "criteria_snapshot_available" in df.columns else 0,
    }


def build_oa_dataset(
    db: Session,
    dataset_mode: str = "INSTITUTIONAL",
) -> pd.DataFrame:
    """Extract historical OA round records and build feature matrix without leakage.
    
    Parameters
    ----------
    db : Session
        Active database session.
    dataset_mode : str
        'INSTITUTIONAL' for genuine institutional outcomes (production default).
        'SYNTHETIC_DEMO' for simulated demonstration data.
        'ALL' only for internal test fixtures that explicitly request both.
    """
    # 1. Fetch appeared OA results with company & visit context, filtered by source_type
    query = (
        db.query(RecruitmentRoundResult, CompanyVisit, Company, Student)
        .join(CompanyVisit, RecruitmentRoundResult.visit_id == CompanyVisit.id)
        .join(Company, RecruitmentRoundResult.company_id == Company.id)
        .join(Student, RecruitmentRoundResult.student_id == Student.id)
        .filter(
            RecruitmentRoundResult.round_name == "OA",
            RecruitmentRoundResult.appeared.is_(True),
            RecruitmentRoundResult.status.in_(["CLEARED", "NOT_CLEARED"]),
        )
    )

    if dataset_mode in ("INSTITUTIONAL", "SYNTHETIC_DEMO"):
        query = query.filter(RecruitmentRoundResult.source_type == dataset_mode)

    records = query.order_by(CompanyVisit.visit_date.asc()).all()

    if not records:
        return pd.DataFrame()

    # Pre-index all assessments for students in records
    student_ids = {student.id for _, _, _, student in records}
    all_assessments = (
        db.query(StudentSkillAssessment)
        .filter(StudentSkillAssessment.student_id.in_(student_ids))
        .all()
    )
    # Group assessments per student: list of assessments
    student_assessments: dict[UUID, list[StudentSkillAssessment]] = {}
    for a in all_assessments:
        student_assessments.setdefault(a.student_id, []).append(a)

    # Pre-index current company criteria for fallback only
    criteria_map = {c.company_id: c for c in db.query(CompanyCriteria).all()}

    # Group all appeared OAs chronologically per student to track prior OA outcomes
    student_history: dict[UUID, list[tuple[date, str]]] = {}
    for r, v, comp, student in records:
        student_history.setdefault(student.id, []).append((v.visit_date, r.status))

    rows = []
    for r, v, comp, student in records:
        # Target label
        label = 1 if r.status == "CLEARED" else 0

        # Prior OA history strictly BEFORE this visit_date (temporal isolation)
        past_events = [
            ev for ev in student_history.get(student.id, [])
            if ev[0] < v.visit_date
        ]
        prior_oa_appeared = len(past_events)
        prior_oa_cleared = sum(1 for ev in past_events if ev[1] == "CLEARED")
        # If no prior OA appeared, clear rate is NaN (not an arbitrary 0.5)
        prior_oa_clear_rate = (
            (prior_oa_cleared / prior_oa_appeared) if prior_oa_appeared > 0 else np.nan
        )

        # 2. Historical Company Criteria: Prioritize CompanyVisit.criteria_snapshot
        crit_snapshot = v.criteria_snapshot or {}
        has_min_cgpa_in_snapshot = "min_cgpa" in crit_snapshot and crit_snapshot["min_cgpa"] is not None

        if has_min_cgpa_in_snapshot:
            criteria_source = "HISTORICAL_SNAPSHOT"
            criteria_snapshot_available = True
            min_cgpa = float(crit_snapshot["min_cgpa"])
            max_active_backlogs = int(crit_snapshot.get("max_active_backlogs", 0))
            company_track = str(crit_snapshot.get("company_track", comp.company_track or "SERVICE"))
        else:
            # Fallback to current company criteria
            criteria_source = "CURRENT_FALLBACK"
            criteria_snapshot_available = False
            crit = criteria_map.get(comp.id)
            min_cgpa = float(crit.min_cgpa) if (crit and crit.min_cgpa is not None) else np.nan
            max_active_backlogs = int(crit.max_active_backlogs) if (crit and crit.max_active_backlogs is not None) else np.nan
            company_track = str(comp.company_track or "SERVICE")

        # 3. Assessment signals: latest valid assessment BEFORE or ON visit_date (assessed_at <= visit_date)
        student_ass = student_assessments.get(student.id, [])
        valid_ass = []
        for a in student_ass:
            if a.assessed_at is None:
                continue
            ass_date = a.assessed_at.date() if isinstance(a.assessed_at, datetime) else a.assessed_at
            if ass_date <= v.visit_date:
                valid_ass.append((ass_date, a))

        if valid_ass:
            # Select latest valid assessment before the OA event
            valid_ass.sort(key=lambda item: item[0], reverse=True)
            chosen_ass = valid_ass[0][1]
            assessment_available = True
            assessment_is_pre_event = True

            aptitude_score = float(chosen_ass.aptitude_score) if chosen_ass.aptitude_score is not None else np.nan
            reasoning_score = float(chosen_ass.reasoning_score) if chosen_ass.reasoning_score is not None else np.nan
            dsa_score = float(chosen_ass.dsa_score) if chosen_ass.dsa_score is not None else np.nan

            cs_parts = []
            for s in (chosen_ass.dbms_score, chosen_ass.os_score, chosen_ass.cn_score, chosen_ass.oop_score):
                if s is not None:
                    cs_parts.append(float(s))
            core_cs_score = (sum(cs_parts) / len(cs_parts)) if cs_parts else np.nan
        else:
            assessment_available = False
            assessment_is_pre_event = False
            aptitude_score = np.nan
            reasoning_score = np.nan
            dsa_score = np.nan
            core_cs_score = np.nan

        # 4. Developer profile: Live platform stats are removed from historical features
        # to eliminate temporal leakage since historical snapshots are unavailable.
        developer_snapshot_available = False

        row = {
            "student_id": str(student.id),
            "visit_date": v.visit_date,
            "company_name": comp.company_name,
            # Data Quality & Provenance Metadata
            "source_type": getattr(r, "source_type", "INSTITUTIONAL"),
            "criteria_source": criteria_source,
            "criteria_snapshot_available": criteria_snapshot_available,
            "assessment_available": assessment_available,
            "assessment_is_pre_event": assessment_is_pre_event,
            "developer_snapshot_available": developer_snapshot_available,
            # Numeric features (np.nan for missing, never arbitrary domain defaults)
            "cgpa": float(student.cgpa) if student.cgpa is not None else np.nan,
            "marks_10": float(student.marks_10) if student.marks_10 is not None else np.nan,
            "marks_12": float(student.marks_12) if student.marks_12 is not None else np.nan,
            "active_backlogs": int(student.active_backlogs) if student.active_backlogs is not None else np.nan,
            "aptitude_score": aptitude_score,
            "reasoning_score": reasoning_score,
            "dsa_score": dsa_score,
            "core_cs_score": core_cs_score,
            "prior_oa_appeared": prior_oa_appeared,
            "prior_oa_cleared": prior_oa_cleared,
            "prior_oa_clear_rate": prior_oa_clear_rate,
            "min_cgpa": min_cgpa,
            "max_active_backlogs": max_active_backlogs,
            # Categorical features
            "branch": (student.branch or "UNKNOWN").upper().strip(),
            "company_track": company_track.upper().strip(),
            # Target Label
            LABEL_COLUMN: label,
        }
        rows.append(row)

    return pd.DataFrame(rows)
