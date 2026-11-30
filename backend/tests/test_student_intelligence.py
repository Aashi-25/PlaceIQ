"""Readiness parity, real demo inference, policy preservation and access controls."""
from datetime import datetime
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.auth import get_current_user
from app.db import get_db
from app.models.tables import Student
from app.models.placement import StudentDeveloperProfile, StudentSkillAssessment
from app.services.diagnosis import company_catalog, student_dict
from app.services.eligibility import evaluate, lockout
from app.services.student_intelligence import build_student_intelligence
from tests.test_placement import seed


@pytest.fixture
def intelligence_client(db):
    seed(db)
    student = db.query(Student).one()
    db.add(StudentDeveloperProfile(student_id=student.id, leetcode_username="test",
        leetcode_total_solved=200, leetcode_medium=100, github_username="test",
        github_public_repos=12, github_followers=10, github_contributions_signal=70))
    db.add_all([
        StudentSkillAssessment(student_id=student.id, assessed_at=datetime(2026, 1, 1), dsa_score=30),
        StudentSkillAssessment(student_id=student.id, assessed_at=datetime(2026, 2, 1),
            dsa_score=80, dbms_score=75, os_score=70, cn_score=78, oop_score=85,
            aptitude_score=82, reasoning_score=77, system_design_score=65),
    ])
    db.commit()
    identity = {"id": str(uuid4()), "role": "STUDENT", "email": "test@example.com", "student_id": str(student.id)}
    app.dependency_overrides[get_db] = lambda: db
    app.dependency_overrides[get_current_user] = lambda: identity
    try:
        with TestClient(app) as client:
            yield client, identity, student
    finally:
        app.dependency_overrides.clear()


@pytest.mark.parametrize("role", ["TPC_COORDINATOR", "ADMIN"])
def test_student_and_staff_share_readiness_policy_and_real_demo_model(db, intelligence_client, role):
    client, identity, student = intelligence_client
    expected_policy = lockout([evaluate(student_dict(student), company["criteria"]) for company in company_catalog(db)])
    portal = client.get("/api/student/dashboard")
    assert portal.status_code == 200, portal.text
    identity.update(role=role, student_id=None)
    staff = client.get(f"/api/students/{student.id}/diagnosis")
    assert staff.status_code == 200, staff.text
    portal, staff = portal.json(), staff.json()
    for track in ("service", "product"):
        assert portal["tracks"][track] == staff["tracks"][track]
        assert staff["tracks"][track]["status"] == "HEURISTIC"
        assert staff["tracks"][track]["score"] is not None
    assert portal["technical_readiness"] == staff["technical_readiness"]
    assert staff["funnel"]["technical_readiness"] == staff["technical_readiness"]
    assert staff["technical_readiness"]["status"] == "HEURISTIC"
    assert portal["oa_readiness"] == staff["oa_readiness"]
    assert staff["funnel"]["oa_readiness"] == staff["oa_readiness"]
    assert staff["oa_readiness"]["status"] == "DEMO_MODEL"
    assert staff["oa_readiness"]["is_synthetic"] is True
    assert staff["oa_readiness"]["dataset_type"] == "SYNTHETIC_DEMO"
    assert "synthetic" in staff["oa_readiness"]["message"].lower()
    assert 0 <= staff["oa_readiness"]["probability"] <= 1
    assert staff["oa_readiness"]["explanation"]["available"] is True
    assert portal["strengths"] == staff["strengths"]
    assert portal["recommendations"] == staff["recommendations"]
    assert portal["evidence_coverage"] == staff["evidence_coverage"]
    assert staff["skill_assessment"]["dsa_score"] == 80
    assert portal["eligibility"] == staff["eligibility"] == expected_policy
    assert staff["eligibility"]["lockout_index"] == 100
    assert portal["companies"] == staff["companies"]
    assert portal["funnel"]["history"] == staff["funnel"]["history"]


def test_shap_failure_has_no_fabricated_contributors(intelligence_client, monkeypatch):
    import shap
    def fail(*args, **kwargs):
        raise RuntimeError("SHAP failure")
    monkeypatch.setattr(shap, "LinearExplainer", fail)
    monkeypatch.setattr(shap, "TreeExplainer", fail)
    client, identity, student = intelligence_client
    identity["role"] = "ADMIN"
    data = client.get(f"/api/students/{student.id}/diagnosis").json()
    assert data["oa_readiness"]["status"] == "DEMO_MODEL"
    explanation = data["oa_readiness"]["explanation"]
    assert explanation["available"] is False
    assert explanation["positive_contributors"] == []
    assert explanation["negative_contributors"] == []


def test_missing_model_preserves_evidence_readiness(intelligence_client, monkeypatch):
    import app.ml.predict as prediction
    monkeypatch.setattr(prediction, "load_oa_artifacts", lambda: (None, None, None))
    client, identity, student = intelligence_client
    identity["role"] = "ADMIN"
    data = client.get(f"/api/students/{student.id}/diagnosis").json()
    assert data["oa_readiness"]["status"] == "UNAVAILABLE"
    assert data["oa_readiness"]["probability"] is None
    assert data["tracks"]["service"]["status"] == "HEURISTIC"
    assert data["technical_readiness"]["status"] == "HEURISTIC"


def test_include_model_false_skips_inference(db, intelligence_client, monkeypatch):
    import app.services.student_intelligence as intelligence
    def fail(*args, **kwargs):
        raise AssertionError("Model must not run")
    monkeypatch.setattr(intelligence, "predict_oa_readiness", fail)
    client, identity, student = intelligence_client
    data = build_student_intelligence(db, student, include_model=False)
    assert data["oa_readiness"]["probability"] is None
    assert data["tracks"]["product"]["score"] is not None
    assert client.get("/api/student/actions").status_code == 200


def test_shared_service_preserves_student_ownership(intelligence_client):
    client, identity, student = intelligence_client
    assert client.get(f"/api/students/{uuid4()}/diagnosis").status_code == 403
    identity["role"] = "TPC_COORDINATOR"
    assert client.get("/api/student/dashboard").status_code == 403


def test_no_evidence_has_no_heuristic_scores(db):
    student = Student(name="No evidence", hashed_roll_no="NO_EVIDENCE")
    db.add(student)
    db.commit()
    data = build_student_intelligence(db, student, include_model=False)
    for result in [*data["tracks"].values(), data["technical_readiness"]]:
        assert result["status"] == "UNAVAILABLE"
        assert result["score"] is None
        assert result["evidence_coverage"] == 0
