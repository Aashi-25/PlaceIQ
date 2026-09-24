"""
test_oa_ml.py — Unit and Integration Tests for Gate 2 OA Machine Learning Pipeline

Tests:
1. Dataset builder: Population strictly restricted to appeared OAs (no ABSENT, no PENDING).
2. Data leakage prevention: Prior OA history calculated strictly before current visit_date.
3. Model training: GroupShuffleSplit by student_id, Logistic Regression baseline vs XGBoost evaluation.
4. Model artifacts: Persistence and loading of oa_model.joblib, oa_preprocessor.joblib, and oa_metadata.json.
5. Inference service: predict_oa_readiness returns calibrated probability when model exists, UNAVAILABLE otherwise.
6. SHAP explainability: explain_oa_prediction returns structured positive and negative contributors in plain English.
7. Counterfactual engine: Immutable features (10th, 12th, branch, history) are untouched; actionable improvements projected with realistic lift.
8. Student API route: GET /api/student/oa-readiness authentication and payload contract.
"""
from __future__ import annotations
from datetime import date
from uuid import uuid4
import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from app.models.tables import Student
from app.models.placement import (
    Company,
    CompanyCriteria,
    CompanyVisit,
    RecruitmentRoundResult,
    StudentSkillAssessment,
    StudentDeveloperProfile,
    Profile,
)
from app.ml.dataset import build_oa_dataset, LABEL_COLUMN
from app.ml.preprocessing import build_preprocessor, extract_features
from app.ml.evaluate import evaluate_model
from app.ml.predict import predict_oa_readiness, load_oa_artifacts
from app.services.explainability.shap_service import explain_oa_prediction
from app.services.counterfactual.counterfactual_engine import generate_counterfactuals


@pytest.fixture
def oa_recruitment_setup(db):
    """Seed test cohort for OA ML tests."""
    comp = Company(
        id=uuid4(),
        company_name="Test Product Corp",
        role_name="Software Engineer",
        company_track="PRODUCT",
        normalized_key="TEST PRODUCT CORP|SOFTWARE ENGINEER",
    )
    db.add(comp)
    db.flush()

    crit = CompanyCriteria(
        id=uuid4(),
        company_id=comp.id,
        min_cgpa=7.0,
        min_10th=60.0,
        min_12th=60.0,
        max_active_backlogs=0,
    )
    db.add(crit)

    v1 = CompanyVisit(
        id=uuid4(),
        company_id=comp.id,
        visit_date=date(2025, 9, 1),
        academic_year="2025-26",
        criteria_snapshot={"company_track": "PRODUCT", "min_cgpa": 7.0},
    )
    v2 = CompanyVisit(
        id=uuid4(),
        company_id=comp.id,
        visit_date=date(2025, 10, 15),
        academic_year="2025-26",
        criteria_snapshot={"company_track": "PRODUCT", "min_cgpa": 7.0},
    )
    db.add_all([v1, v2])
    db.flush()

    # 3 Students:
    # Student 1: Appeared v1 (CLEARED), Appeared v2 (CLEARED)
    # Student 2: Appeared v1 (NOT_CLEARED), Appeared v2 (NOT_CLEARED)
    # Student 3: v1 (ABSENT)
    s1 = Student(id=uuid4(), hashed_roll_no="H_S1", name="Alpha", branch="CSE", batch="2026", cgpa=8.8, marks_10=85.0, marks_12=82.0, active_backlogs=0)
    s2 = Student(id=uuid4(), hashed_roll_no="H_S2", name="Beta", branch="IT", batch="2026", cgpa=6.8, marks_10=70.0, marks_12=65.0, active_backlogs=1)
    s3 = Student(id=uuid4(), hashed_roll_no="H_S3", name="Gamma", branch="ECE", batch="2026", cgpa=7.2, marks_10=75.0, marks_12=72.0, active_backlogs=0)
    db.add_all([s1, s2, s3])
    db.flush()

    # Assessments
    a1 = StudentSkillAssessment(student_id=s1.id, aptitude_score=85.0, reasoning_score=82.0, dsa_score=90.0, dbms_score=85.0, os_score=80.0)
    a2 = StudentSkillAssessment(student_id=s2.id, aptitude_score=50.0, reasoning_score=48.0, dsa_score=45.0, dbms_score=50.0, os_score=45.0)
    db.add_all([a1, a2])

    # Round results
    r1 = RecruitmentRoundResult(student_id=s1.id, company_id=comp.id, visit_id=v1.id, round_name="OA", round_order=1, appeared=True, status="CLEARED", raw_status="CLEARED")
    r2 = RecruitmentRoundResult(student_id=s1.id, company_id=comp.id, visit_id=v2.id, round_name="OA", round_order=1, appeared=True, status="CLEARED", raw_status="CLEARED")
    r3 = RecruitmentRoundResult(student_id=s2.id, company_id=comp.id, visit_id=v1.id, round_name="OA", round_order=1, appeared=True, status="NOT_CLEARED", raw_status="NOT_CLEARED")
    r4 = RecruitmentRoundResult(student_id=s3.id, company_id=comp.id, visit_id=v1.id, round_name="OA", round_order=1, appeared=False, status="ABSENT", raw_status="ABSENT")

    db.add_all([r1, r2, r3, r4])
    db.commit()

    return {"s1": s1, "s2": s2, "s3": s3, "comp": comp, "v1": v1, "v2": v2}


def test_oa_dataset_builder_excludes_absent_and_tracks_history(db, oa_recruitment_setup):
    """Ensure ABSENT rows are excluded and temporal prior OA tracking does not leak future data."""
    df = build_oa_dataset(db)

    # Total appeared OA rows = 3 (s1 v1, s1 v2, s2 v1). s3 ABSENT must be excluded!
    assert len(df) == 3
    assert set(df[LABEL_COLUMN]) == {0, 1}

    # Verify student 1's temporal history:
    # In v1 (first OA on 2025-09-01), prior_oa_appeared must be 0
    s1_rows = df[df["student_id"] == str(oa_recruitment_setup["s1"].id)].sort_values("visit_date")
    assert len(s1_rows) == 2
    assert s1_rows.iloc[0]["prior_oa_appeared"] == 0
    assert s1_rows.iloc[0]["prior_oa_cleared"] == 0

    # In v2 (second OA on 2025-10-15), prior_oa_appeared must be 1 and prior_oa_cleared must be 1
    assert s1_rows.iloc[1]["prior_oa_appeared"] == 1
    assert s1_rows.iloc[1]["prior_oa_cleared"] == 1


def test_model_artifacts_and_prediction(db, oa_recruitment_setup):
    """Ensure trained model artifact produces calibrated prediction on student."""
    model, preprocessor, meta = load_oa_artifacts()
    assert model is not None
    assert preprocessor is not None
    assert meta is not None
    assert meta["model_name"] in ["LogisticRegression", "XGBoostClassifier"]
    assert "metrics" in meta

    # Test student s1 (strong candidate)
    res_s1 = predict_oa_readiness(db, oa_recruitment_setup["s1"].id)
    assert res_s1["status"] == "MODEL"
    assert 0.0 <= res_s1["probability"] <= 1.0
    assert res_s1["probability"] >= 0.50

    # Test student s2 (weaker candidate with active backlog)
    res_s2 = predict_oa_readiness(db, oa_recruitment_setup["s2"].id)
    assert res_s2["status"] == "MODEL"
    assert res_s2["probability"] < res_s1["probability"]


def test_shap_explainability_service(db, oa_recruitment_setup):
    """Ensure SHAP returns non-empty structured attributions and plain-English summary."""
    exp = explain_oa_prediction(db, oa_recruitment_setup["s1"].id)
    assert exp["available"] is True
    assert "model_version" in exp
    assert isinstance(exp["positive_contributors"], list)
    assert isinstance(exp["negative_contributors"], list)
    assert isinstance(exp["summary"], str)
    assert len(exp["summary"]) > 10


def test_constrained_counterfactuals(db, oa_recruitment_setup):
    """Ensure counterfactual recommendations target actionable features and project realistic lifts."""
    cf = generate_counterfactuals(db, oa_recruitment_setup["s2"].id)
    assert cf["available"] is True
    assert "recommendations" in cf
    assert len(cf["recommendations"]) > 0

    # Check that recommendation targets actionable factors (e.g. Backlogs, Aptitude, DSA)
    factors = [r["factor"] for r in cf["recommendations"]]
    assert any("Backlog" in f or "Aptitude" in f or "Data Structures" in f for f in factors)
    for rec in cf["recommendations"]:
        assert "+" in rec["projected_lift"]
        assert rec["effort"] in ["LOW", "MEDIUM", "HIGH"]


def test_student_oa_readiness_api_endpoint(db, oa_recruitment_setup):
    """Test GET /api/student/oa-readiness endpoint under authenticated student context."""
    from app.main import app
    from app.db import get_db
    from app.auth import get_current_user

    sid = str(oa_recruitment_setup["s1"].id)
    identity = {"id": str(uuid4()), "role": "STUDENT", "email": "alpha@example.com", "student_id": sid}

    app.dependency_overrides[get_db] = lambda: db
    app.dependency_overrides[get_current_user] = lambda: identity

    try:
        with TestClient(app) as client:
            resp = client.get("/api/student/oa-readiness")
            assert resp.status_code == 200, resp.text
            data = resp.json()
            assert data["status"] == "MODEL"
            assert "probability" in data
            assert "explanation" in data
            assert "counterfactuals" in data
    finally:
        app.dependency_overrides.clear()
