import pytest
from unittest.mock import patch, MagicMock
from uuid import uuid4
from fastapi.testclient import TestClient

from app.db import get_db
from app.auth import get_current_user
from app.main import app
from app.models.tables import Student
from app.models.placement import StudentProject
from app.services.ingestion import hash_roll
from app.services.verification.url_checker import check_live_url
from app.services.verification.github_inspector import parse_github_url, inspect_github_repo
from app.services.verification.project_verifier import auto_verify_project


def test_parse_github_url():
    owner, repo = parse_github_url("https://github.com/torvalds/linux.git")
    assert owner == "torvalds"
    assert repo == "linux"

    owner, repo = parse_github_url("github.com/facebook/react")
    assert owner == "facebook"
    assert repo == "react"

    owner, repo = parse_github_url("invalid_url")
    assert owner is None
    assert repo is None


def test_check_live_url_none():
    res = check_live_url(None)
    assert res["checked"] is False
    assert res["is_live"] is False


@patch("requests.head")
def test_check_live_url_success(mock_head):
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.headers = {"Server": "Vercel"}
    mock_head.return_value = mock_resp

    res = check_live_url("https://my-app.vercel.app")
    assert res["checked"] is True
    assert res["is_live"] is True
    assert res["status_code"] == 200
    assert res["server"] == "Vercel"


@patch("requests.get")
def test_inspect_github_repo_success(mock_get):
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {
        "fork": False,
        "language": "Python",
        "stargazers_count": 12,
        "forks_count": 3,
        "open_issues_count": 1,
        "default_branch": "main",
        "pushed_at": "2026-03-01T10:00:00Z",
    }
    mock_get.return_value = mock_resp

    res = inspect_github_repo("https://github.com/testuser/placeiq-project")
    assert res["checked"] is True
    assert res["exists"] is True
    assert res["primary_language"] == "Python"
    assert res["stars"] == 12
    assert res["is_fork"] is False


@pytest.fixture
def sample_student_and_project(db):
    s = Student(
        id=uuid4(),
        hashed_roll_no=hash_roll("VERIFY_TEST_01"),
        name="Aarav Gupta",
        branch="CSE",
        batch=2026,
    )
    db.add(s)
    db.commit()
    db.refresh(s)

    p = StudentProject(
        id=uuid4(),
        student_id=s.id,
        title="Distributed Key-Value Store",
        description="High-performance raft consensus store",
        project_type="SYSTEMS",
        live_url="https://kvstore.dev",
        github_url="https://github.com/aarav/kvstore",
        verification_status="UNVERIFIED",
    )
    db.add(p)
    db.commit()
    db.refresh(p)
    return s, p


@patch("app.services.verification.project_verifier.check_live_url")
@patch("app.services.verification.project_verifier.inspect_github_repo")
def test_auto_verify_project_orchestration(mock_gh, mock_url, db, sample_student_and_project):
    s, p = sample_student_and_project
    mock_url.return_value = {
        "checked": True,
        "is_live": True,
        "status_code": 200,
        "response_time_ms": 150.0,
        "reason": "OK",
    }
    mock_gh.return_value = {
        "checked": True,
        "exists": True,
        "owner": "aarav",
        "repo_name": "kvstore",
        "primary_language": "Go",
        "is_fork": False,
        "reason": "Verified",
    }

    report = auto_verify_project(p, apply=True, db=db)
    assert report["verdict"] == "PASSED_FULL"
    assert report["recommended_status"] == "AUTO_VERIFIED"
    assert report["applied"] is True
    assert p.verification_status == "AUTO_VERIFIED"
    assert p.verified is True


@patch("app.services.verification.project_verifier.check_live_url")
@patch("app.services.verification.project_verifier.inspect_github_repo")
def test_tpc_auto_check_endpoint(mock_gh, mock_url, db, sample_student_and_project):
    s, p = sample_student_and_project
    mock_url.return_value = {"checked": True, "is_live": True, "status_code": 200, "response_time_ms": 120.0, "reason": "OK"}
    mock_gh.return_value = {"checked": True, "exists": True, "owner": "aarav", "repo_name": "kvstore", "primary_language": "Go", "is_fork": False, "reason": "Verified"}

    def fake_tpc():
        return {"id": str(uuid4()), "email": "tpc@placeiq.edu", "role": "TPC_COORDINATOR"}

    app.dependency_overrides[get_db] = lambda: db
    app.dependency_overrides[get_current_user] = fake_tpc

    client = TestClient(app)
    resp = client.post(f"/api/tpc/students/{s.id}/projects/{p.id}/auto-check?apply=true")
    app.dependency_overrides.clear()

    assert resp.status_code == 200
    data = resp.json()
    assert "report" in data
    assert data["report"]["verdict"] == "PASSED_FULL"
    assert data["project"]["verification_status"] == "AUTO_VERIFIED"
