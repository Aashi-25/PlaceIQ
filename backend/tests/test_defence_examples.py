"""Full supplied-data API checks in isolated databases, including real XLSX files."""
import io
import pandas as pd
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from fastapi.testclient import TestClient
from app.db import Base, get_db
from app.auth import get_current_user
from app.main import app

FIXTURE_CSVS = {
    "students": (
        "roll_no,name,branch,batch,cgpa,marks_10,marks_12,active_backlogs\n"
        "001,Test Student A,CSE,2027,8.7,84,57,0\n"
        "002,Test Student B,CSE,2027,8,80,75,1\n"
        "003,Test Student C,CSE,2027,9.3,89,92,0\n"
        "004,Test Student D,CSE,2027,9.0,78,72,1\n"
        "005,Test Student E,CSE,2027,8.5,82,88,0\n"
    ),
    "company-criteria": (
        "company_name,role_name,company_track,min_cgpa,min_10th,min_12th,max_active_backlogs,branches,batches\n"
        "Test Recruiter,SDE,PRODUCT,7,60,60,0,CSE,2027\n"
        "Test Open Recruiter,Developer,SERVICE,6,0,0,0,,\n"
    ),
    "company-visits": (
        "company_name,role_name,visit_date,academic_year\n"
        "Test Recruiter,SDE,2026-09-01,2026-27\n"
    ),
    "oa-results": (
        "\n"
        "roll_no,company_name,role_name,visit_date,appeared,status\n"
        "001,Test Recruiter,SDE,2026-09-01,true,CLEARED\n"
        "002,Test Recruiter,SDE,2026-09-01,false,ABSENT\n"
    ),
    "recruitment-rounds": (
        "roll_no,company_name,role_name,visit_date,round_name,round_order,appeared,status\n"
        "001,Test Recruiter,SDE,2026-09-01,TECHNICAL 1,2,true,PENDING\n"
    ),
    "skill-assessments": (
        "roll_no,dsa_score,dbms_score,os_score,cn_score,oop_score,system_design_score,aptitude_score,reasoning_score,assessment_source,assessed_at\n"
        "001,84,78,76,80,85,68,88,84,INSTITUTIONAL_ASSESSMENT,2026-08-20\n"
        "002,65,70,62,68,72,55,74,70,INSTITUTIONAL_ASSESSMENT,2026-08-20\n"
        "003,92,88,85,84,90,78,91,89,INSTITUTIONAL_ASSESSMENT,2026-08-20\n"
        "004,78,82,79,81,79,62,85,81,ONLINE_TEST,2026-08-21\n"
        "005,58,65,55,60,68,48,69,62,ONLINE_TEST,2026-08-21\n"
    ),
    "mock-assessments": (
        "roll_no,dsa_score,aptitude_score,reasoning_score,assessment_source,assessed_at\n"
        "001,86,90,86,INSTITUTIONAL_ASSESSMENT,2026-08-28\n"
        "002,70,76,73,INSTITUTIONAL_ASSESSMENT,2026-08-28\n"
        "003,94,93,90,INSTITUTIONAL_ASSESSMENT,2026-08-28\n"
        "004,78,82,79,ONLINE_TEST,2026-08-29\n"
        "005,58,65,55,ONLINE_TEST,2026-08-29\n"
    ),
}
KINDS = ("students", "company-criteria", "company-visits", "oa-results", "recruitment-rounds")


@pytest.mark.parametrize("extension", ["csv", "xlsx"])
def test_supplied_files_upload_persist_reopen_fetch(tmp_path, extension):
    engine = create_engine("sqlite:///" + str(tmp_path / "defence.sqlite"), connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)

    def database():
        with Session(engine) as db:
            yield db

    app.dependency_overrides[get_db] = database
    app.dependency_overrides[get_current_user] = lambda: {
        "id": "00000000-0000-0000-0000-000000000001",
        "role": "ADMIN",
        "email": "isolated@test.invalid",
        "student_id": None,
    }
    try:
        with TestClient(app) as browser:
            for kind in KINDS:
                payload = FIXTURE_CSVS[kind].encode("utf-8")
                if extension == "xlsx":
                    stream = io.BytesIO()
                    data = pd.read_csv(io.BytesIO(payload), dtype=str, keep_default_na=False)
                    with pd.ExcelWriter(stream, engine="openpyxl") as writer:
                        pd.DataFrame([["Defence test workbook"]]).to_excel(writer, sheet_name="Records", header=False, index=False)
                        data.to_excel(writer, sheet_name="Records", startrow=2, index=False)
                    payload = stream.getvalue()
                url = f"/api/uploads/{kind}"
                params = {"sheet": "Records"} if extension == "xlsx" else {}
                before = browser.get("/api/imports").json()
                preview = browser.post(url, params={**params, "mode": "validate"}, files={"file": (kind + "." + extension, payload)})
                assert preview.status_code == 200, preview.text
                assert preview.json()["rows_rejected"] == 0, preview.json()
                assert browser.get("/api/imports").json() == before
                saved = browser.post(url, params={**params, "mode": "import"}, files={"file": (kind + "." + extension, payload)})
                assert saved.status_code == 200, saved.text
                assert saved.json()["rows_rejected"] == 0, saved.json()
                assert browser.get(f"/api/imports/{saved.json()['import_id']}?download=true").text.strip() == "row,field,error"
            roster = browser.get("/api/students").json()
            assert len(roster) == 5
            assert len(browser.get("/api/companies").json()) == 2
            for student in roster:
                result = browser.get(f"/api/students/{student['id']}/diagnosis")
                assert result.status_code == 200, result.text
                data = result.json()
                name = student["name"]
                expected = {
                    "Test Student A": 50,
                    "Test Student B": 100,
                    "Test Student C": 0,
                    "Test Student D": 100,
                    "Test Student E": 0,
                }
                assert data["eligibility"]["lockout_index"] == expected[name]
                assert data["funnel"]["oa_readiness"]["status"] in ("MODEL", "DEMO_MODEL")
                assert len(data["funnel"]["history"]) == (2 if name.endswith(" A") else 1 if name.endswith(" B") else 0)
            dashboard = browser.get("/api/tpc/dashboard").json()
            assert dashboard["total_students"] == 5
            assert dashboard["eligible_students"] == 3
            assert dashboard["eligibility_locked"] == 3
            assert browser.get("/api/tpc/dashboard?batch=2028").json()["total_students"] == 0
            assert len(browser.get("/api/imports").json()) == 5
            for assess_kind in ("skill-assessments", "mock-assessments"):
                subset_csv = FIXTURE_CSVS[assess_kind].encode("utf-8")
                assess_res = browser.post(f"/api/uploads/{assess_kind}?mode=import", files={"file": (f"{assess_kind}.csv", subset_csv)})
                assert assess_res.status_code == 200, assess_res.text
                assert assess_res.json()["rows_rejected"] == 0, assess_res.json()
            response = browser.post("/api/actions", json={"student_ids": [s["id"] for s in roster], "type": "coding", "description": "Isolated defence verification plan"})
            assert response.status_code == 201, response.text
            assert response.json()["created"] == 5
        engine.dispose()
        with TestClient(app) as browser:
            assert len(browser.get("/api/students").json()) == 5
            assert len(browser.get("/api/actions").json()) == 5
    finally:
        app.dependency_overrides.clear()
        engine.dispose()
