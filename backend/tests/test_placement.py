import io
from uuid import uuid4
import pandas as pd
import pytest
from fastapi.testclient import TestClient
from app.models.tables import Student
from app.models.placement import Company, CompanyVisit, RecruitmentRoundResult, ImportRun, Profile
from app.services.eligibility import evaluate, lockout, recommendations, IMMUTABLE
from app.services.ingestion import ingest, parse_file, hash_roll, normalize_status, oa_label
from app.services.diagnosis import diagnosis

STUDENT = dict(roll_no="001", name="Test Student", branch="CSE", batch="2027", cgpa="8.7", marks_10="84", marks_12="57", active_backlogs="0")
COMPANY = dict(company_name="Example", role_name="SDE", company_track="PRODUCT", min_cgpa="7", min_10th="60", min_12th="60", max_active_backlogs="0")
VISIT = dict(company_name="Example", role_name="SDE", visit_date="2026-09-01", academic_year="2026-27")
ROUND = dict(roll_no="001", company_name="Example", role_name="SDE", visit_date="2026-09-01", appeared="true", status="Selected")
POLICY = dict(min_cgpa=7, min_10th=60, min_12th=60, max_active_backlogs=0)
PROFILE = dict(cgpa=8.7, marks_10=84, marks_12=57, active_backlogs=0, branch="CSE", batch=2027)


def seed(db):
    for kind, row in (("students", STUDENT), ("company-criteria", COMPANY), ("company-visits", VISIT)):
        report = ingest(db, kind, [(2, row)], [])
        assert report["rows_accepted"] == 1, report
    db.commit()


@pytest.mark.parametrize("changes,status,factor", [({}, "BLOCKED", "marks_12"), ({"marks_12": 70, "active_backlogs": 1}, "BLOCKED", "active_backlogs"), ({"marks_12": 70}, "ELIGIBLE", None), ({"marks_12": None}, "UNKNOWN", None)])
def test_policy(changes, status, factor):
    result = evaluate({**PROFILE, **changes}, POLICY)
    assert result["status"] == status
    if factor:
        assert result["reasons"][0]["factor"] == factor


def test_lockout():
    blocked = evaluate(PROFILE, POLICY)
    eligible = evaluate({**PROFILE, "marks_12": 80}, POLICY)
    assert lockout([blocked] * 34 + [eligible] * 20)["lockout_index"] == 62.96
    assert lockout([])["lockout_index"] is None
    assert not lockout([evaluate(PROFILE, None)])["is_complete"]


def test_branch_batch_and_manual_criteria():
    assert evaluate(PROFILE, {**POLICY, "branches": ["ECE"]})["status"] == "BLOCKED"
    assert evaluate({**PROFILE, "marks_12": 70}, {**POLICY, "additional_criteria": {"citizenship": "verify"}})["status"] == "UNKNOWN"


def test_actionability_counts_complete_unlocks():
    student = {**PROFILE, "active_backlogs": 1}
    companies = [{"id": "a", **evaluate(student, POLICY)}, {"id": "b", **evaluate(student, {**POLICY, "min_12th": 0})}]
    actions = recommendations(student, companies, {"a": POLICY, "b": {**POLICY, "min_12th": 0}})
    assert all(a["factor"] not in IMMUTABLE for a in actions)
    assert next(a for a in actions if a["factor"] == "active_backlogs")["additional_companies"] == 1


@pytest.mark.parametrize("raw,status,label", [("Selected", "CLEARED", 1), ("NO", "NOT_CLEARED", 0), ("ABSENT", "ABSENT", None)])
def test_oa_labels(raw, status, label):
    assert normalize_status(raw) == status
    assert oa_label(status != "ABSENT", status) == label
    assert oa_label(False, "CLEARED") is None


def test_hash_normalization():
    assert hash_roll("  ab001 ") == hash_roll("AB001")
    assert hash_roll("001") != hash_roll("1")


def test_csv_header_aliases_and_leading_zeroes():
    payload = b"Student Master\nRoll No,Student Name,CGPA\n001,Test,8.5\n"
    rows, _ = parse_file(payload, "master.csv", "students")
    assert rows == [(3, {"roll_no": "001", "name": "Test", "cgpa": "8.5"})]
    with pytest.raises(ValueError, match="Multiple columns"):
        parse_file(b"Roll No,Enrollment No,Name\n1,1,A", "test.csv", "students")


def test_excel_sheet_header_detection():
    stream = io.BytesIO()
    with pd.ExcelWriter(stream, engine="openpyxl") as writer:
        pd.DataFrame([["Recruitment", "", ""], ["Roll Number", "Name", "CGPA"], ["001", "A", "8.7"]]).to_excel(writer, sheet_name="Master", index=False, header=False)
    rows, _ = parse_file(stream.getvalue(), "test.xlsx", "students", "Master")
    assert rows[0][0] == 3
    assert rows[0][1]["roll_no"] == "001"


def test_validation_duplicates_missing_and_ranges(db):
    report = ingest(db, "students", [(2, STUDENT), (3, STUDENT), (4, {**STUDENT, "roll_no": "002", "cgpa": "11.4"}), (5, {**STUDENT, "roll_no": ""}), (6, {**STUDENT, "roll_no": "003", "cgpa": "nan"})], [])
    assert (report["rows_accepted"], report["rows_rejected"]) == (1, 4)
    assert [e["row"] for e in report["errors"]] == [3, 4, 5, 6]
    student = db.query(Student).one()
    assert student.enrollment_no is None
    assert student.hashed_roll_no == hash_roll("001")
    db.rollback()
    assert db.query(Student).count() == 0


def test_end_to_end_history_and_snapshot(db):
    seed(db)
    assert ingest(db, "oa-results", [(2, ROUND)], [])["rows_accepted"] == 1
    assert ingest(db, "oa-results", [(2, ROUND)], [])["rows_rejected"] == 1
    assert ingest(db, "company-criteria", [(2, {**COMPANY, "min_12th": "0"})], [])["rows_accepted"] == 1
    assert db.query(CompanyVisit).one().criteria_snapshot["min_12th"] == 60
    result = diagnosis(db, db.query(Student).one())
    assert result["eligibility"]["eligible_companies"] == 1
    assert result["funnel"]["history"][0]["oa_label"] == 1
    assert result["funnel"]["oa_readiness"]["status"] == "DEMO_MODEL"
    assert result["funnel"]["oa_readiness"]["is_synthetic"] is True
    assert "hashed_roll_no" not in result["student"]
    assert db.query(RecruitmentRoundResult).one().raw_status == "Selected"


def test_round_rejects_unknown_and_contradictory_data(db):
    seed(db)
    for row in ({**ROUND, "roll_no": "unknown"}, {**ROUND, "company_name": "unknown"}, {**ROUND, "visit_date": "2020-01-01"}, {**ROUND, "appeared": "false"}, {**ROUND, "status": "ABSENT", "appeared": "true"}):
        assert ingest(db, "oa-results", [(2, row)], [])["rows_rejected"] == 1
    assert ingest(db, "oa-results", [(2, {**ROUND, "status": "ABSENT", "appeared": "false"})], [])["rows_accepted"] == 1
    assert db.query(RecruitmentRoundResult).one().status == "ABSENT"


@pytest.fixture
def client(db):
    from app.main import app
    from app.db import get_db
    from app.auth import get_current_user
    identity = {"id": str(uuid4()), "role": "ADMIN", "email": "test@example.com", "student_id": None}
    app.dependency_overrides[get_db] = lambda: db
    app.dependency_overrides[get_current_user] = lambda: identity
    with TestClient(app) as client:
        yield client, identity
    app.dependency_overrides.clear()


def test_api_import_diagnosis_and_rbac(db, client):
    browser, identity = client
    seed(db)
    student = db.query(Student).one()
    sid = str(student.id)
    assert browser.get(f"/api/students/{sid}/diagnosis").json()["eligibility"]["blocked_companies"] == 1
    identity.update(role="STUDENT", student_id=sid)
    assert browser.get(f"/api/students/{sid}/diagnosis").status_code == 200
    assert browser.get(f"/api/students/{uuid4()}/diagnosis").status_code == 403
    assert browser.get("/api/tpc/dashboard").status_code == 403
    assert browser.get("/students/").status_code == 403
    assert browser.post("/api/companies", json=COMPANY).status_code == 403
    identity.update(role="TPC_COORDINATOR", student_id=None)
    assert browser.get("/api/tpc/dashboard").status_code == 200
    assert browser.post("/api/uploads/company-criteria", files={"file": ("test.csv", b"a,b\n1,2")}).status_code == 403


def test_api_validation_never_persists(db, client):
    browser, _ = client
    payload = (",".join(STUDENT) + "\n" + ",".join(STUDENT.values())).encode()
    response = browser.post("/api/uploads/students?mode=validate", files={"file": ("students.csv", payload)})
    assert response.status_code == 200, response.text
    assert response.json()["rows_accepted"] == 1
    assert db.query(Student).count() == 0
    response = browser.post("/api/uploads/students?mode=import", files={"file": ("students.csv", payload)})
    assert response.status_code == 200, response.text
    assert db.query(Student).count() == 1
    report_id = response.json()["import_id"]
    assert db.query(ImportRun).count() == 1
    assert browser.get(f"/api/imports/{report_id}?download=true").status_code == 200


def test_action_plans_persist(db, client):
    seed(db)
    browser, _ = client
    sid = str(db.query(Student).one().id)
    response = browser.post("/api/actions", json={"student_ids": [sid], "type": "off_campus", "description": "Target companies without board cutoffs"})
    assert response.status_code == 201, response.text
    assert len(browser.get("/api/actions").json()) == 1


def test_real_auth_uses_profiles_not_user_metadata(db, monkeypatch):
    from types import SimpleNamespace
    from app.main import app
    from app.db import get_db
    from app import auth
    uid = uuid4()
    db.add(Profile(id=uid, email="test@example.com", role="STUDENT"))
    db.commit()
    fake = SimpleNamespace(id=str(uid), email="test@example.com", user_metadata={"role": "ADMIN"})
    monkeypatch.setattr(auth._supabase.auth, "get_user", lambda token: SimpleNamespace(user=fake))
    app.dependency_overrides[get_db] = lambda: db
    try:
        with TestClient(app) as browser:
            assert browser.get("/api/me").status_code == 401
            response = browser.get("/api/me", headers={"Authorization": "Bearer test"})
            assert response.json()["role"] == "STUDENT"
            assert browser.get("/api/admin/audit", headers={"Authorization": "Bearer test"}).status_code == 403
    finally:
        app.dependency_overrides.clear()


def test_admin_role_changes_and_invalid_link(db, client):
    seed(db)
    browser, identity = client
    profile = Profile(id=uuid4(), email="staff@example.com", role="MENTOR")
    db.add(profile)
    db.commit()
    url = f"/api/admin/profiles/{profile.id}"
    assert browser.put(url, json={"role": "STUDENT"}).status_code == 422
    sid = str(db.query(Student).one().id)
    assert browser.put(url, json={"role": "STUDENT", "student_id": sid}).status_code == 200
    assert db.get(Profile, profile.id).student_id == db.query(Student).one().id
    identity["role"] = "MENTOR"
    assert browser.put(url, json={"role": "ADMIN"}).status_code == 403


def test_malformed_workbook_is_validation_error(client):
    browser, _ = client
    response = browser.post("/api/uploads/students", files={"file": ("broken.xlsx", b"not an Excel workbook")})
    assert response.status_code == 422


def test_skill_assessment_ingestion_and_readiness_update(client, db):
    browser, identity = client
    identity["role"] = "TPC_COORDINATOR"

    # 1. Ingest student master first
    student_csv = "roll_no,name,branch,batch,cgpa,marks_10,marks_12,active_backlogs\nCS101,Aarav Patel,CSE,2025,8.2,85.0,82.0,0\n"
    res_s = browser.post("/api/uploads/students?mode=import", files={"file": ("students.csv", student_csv.encode("utf-8"))})
    assert res_s.status_code == 200
    assert res_s.json()["rows_accepted"] == 1

    # 2. Test out-of-range score validation (<0 or >100)
    bad_assessment_csv = "roll_no,dsa_score,dbms_score,os_score,cn_score,oop_score,system_design_score,aptitude_score,reasoning_score,assessment_source\nCS101,105.0,80.0,75.0,70.0,85.0,60.0,80.0,75.0,INSTITUTIONAL_MOCK\n"
    res_bad = browser.post("/api/uploads/skill-assessments?mode=validate", files={"file": ("assessments.csv", bad_assessment_csv.encode("utf-8"))})
    assert res_bad.status_code == 200
    assert res_bad.json()["rows_rejected"] == 1

    # 3. Test valid skill-assessments upload
    valid_csv = "roll_no,dsa_score,dbms_score,os_score,cn_score,oop_score,system_design_score,aptitude_score,reasoning_score,assessment_source,assessed_at\nCS101,88.0,82.0,79.0,75.0,85.0,70.0,90.0,85.0,INSTITUTIONAL_MOCK,2025-05-15\n"
    res_valid = browser.post("/api/uploads/skill-assessments?mode=import", files={"file": ("assessments.csv", valid_csv.encode("utf-8"))})
    assert res_valid.status_code == 200
    assert res_valid.json()["rows_accepted"] == 1

    # 4. Verify StudentSkillAssessment persisted in DB
    from app.models.placement import StudentSkillAssessment
    assessment = db.query(StudentSkillAssessment).first()
    assert assessment is not None
    assert assessment.dsa_score == 88.0
    assert assessment.aptitude_score == 90.0
    assert assessment.assessment_source == "INSTITUTIONAL_MOCK"

    # 5. Verify student diagnosis and radar reflect the new assessment
    student = db.query(Student).filter_by(name="Aarav Patel").first()
    identity["role"] = "STUDENT"
    identity["student_id"] = str(student.id)
    dash_res = browser.get("/api/student/dashboard")
    assert dash_res.status_code == 200
    dash_data = dash_res.json()
    radar = {r["axis"]: r for r in dash_data["radar_skills"]}
    assert radar["CS Fundamentals"]["available"] is True
    assert radar["CS Fundamentals"]["score"] > 70.0
    assert dash_data["tracks"]["service"]["evidence_coverage"] > 0


def test_companies_intelligence_cohort_and_snapshots(db, client):
    browser, identity = client
    seed(db)
    # Add a second student in batch 2026 blocked by CGPA after loosening 12th cutoff
    assert ingest(db, "students", [(3, {**STUDENT, "roll_no": "R2", "name": "Bina", "cgpa": "6.0", "marks_12": "75", "batch": "2026"})], [])["rows_accepted"] == 1
    assert ingest(db, "company-criteria", [(2, {**COMPANY, "min_12th": "50"})], [])["rows_accepted"] == 1

    identity.update(role="STUDENT", student_id=str(db.query(Student).first().id))
    assert browser.get("/api/companies/intelligence").status_code == 403

    identity.update(role="TPC_COORDINATOR", student_id=None)
    res = browser.get("/api/companies/intelligence")
    assert res.status_code == 200, res.text
    payload = res.json()
    assert payload["cohort_size"] == 2
    assert payload["available_batches"] == [2026, 2027]
    assert len(payload["companies"]) == 1
    comp = payload["companies"][0]
    assert comp["eligible_count"] == 1
    assert comp["blocked_count"] == 1
    assert comp["primary_bottleneck"] == "cgpa"
    assert comp["primary_bottleneck_count"] == 1
    assert comp["snapshot_differs"] is True
    assert len(comp["visits"]) == 1
    assert comp["visits"][0]["criteria_snapshot"]["min_12th"] == 60

    filtered = browser.get("/api/companies/intelligence?batch=2027").json()
    assert filtered["cohort_size"] == 1
    assert filtered["companies"][0]["eligible_count"] == 1
    assert filtered["companies"][0]["blocked_count"] == 0


