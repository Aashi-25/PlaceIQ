"""Full supplied-data API checks in isolated databases, including real XLSX files."""
import io
from pathlib import Path
import pandas as pd
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from fastapi.testclient import TestClient
from app.db import Base, get_db
from app.auth import get_current_user
from app.main import app

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"
KINDS = ("students", "company-criteria", "company-visits", "oa-results", "recruitment-rounds")


@pytest.mark.parametrize("extension", ["csv", "xlsx"])
def test_supplied_files_upload_persist_reopen_fetch(tmp_path, extension):
    engine = create_engine("sqlite:///" + str(tmp_path / "defence.sqlite"), connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    def database():
        with Session(engine) as db:
            yield db
    app.dependency_overrides[get_db] = database
    app.dependency_overrides[get_current_user] = lambda: {"id": "00000000-0000-0000-0000-000000000001", "role": "ADMIN", "email": "isolated@test.invalid", "student_id": None}
    try:
        with TestClient(app) as browser:
            for kind in KINDS:
                payload = (EXAMPLES / (kind + ".csv")).read_bytes()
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
                expected = {"Synthetic Student A": 50, "Synthetic Student B": 100, "Synthetic Student C": 0, "Synthetic Student D": 100, "Synthetic Student E": 0}
                assert data["eligibility"]["lockout_index"] == expected[name]
                assert data["funnel"]["oa_readiness"]["status"] == "DEMO_MODEL"
                assert data["funnel"]["oa_readiness"]["is_synthetic"] is True
                assert len(data["funnel"]["history"]) == (2 if name.endswith(" A") else 1 if name.endswith(" B") else 0)
            dashboard = browser.get("/api/tpc/dashboard").json()
            assert dashboard["total_students"] == 5
            assert dashboard["eligible_students"] == 3
            assert dashboard["eligibility_locked"] == 3
            assert browser.get("/api/tpc/dashboard?batch=2028").json()["total_students"] == 0
            assert len(browser.get("/api/imports").json()) == 5
            for assess_kind in ("skill-assessments", "mock-assessments"):
                raw_df = pd.read_csv(EXAMPLES / f"{assess_kind}.csv", dtype=str, keep_default_na=False)
                subset_csv = raw_df[raw_df["roll_no"].isin(["001", "002", "003", "004", "005"])].to_csv(index=False).encode("utf-8")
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
