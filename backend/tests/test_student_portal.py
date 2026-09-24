import time
from uuid import uuid4
import pytest
from fastapi.testclient import TestClient

from app.db import get_db
from app.auth import get_current_user
from app.main import app
from app.models.tables import Student
from app.models.placement import (
    StudentDeveloperProfile,
    StudentProject,
    StudentInternship,
)
from app.services.platforms.normalization import (
    competitive_coding_score,
    github_evidence_score,
    profile_completion,
)
from app.services.readiness import service_track, product_track, technical
from app.services.ingestion import hash_roll


@pytest.fixture
def student_data(db):
    s1 = Student(
        id=uuid4(),
        hashed_roll_no=hash_roll("STU001"),
        name="Alex River",
        branch="CSE",
        batch=2026,
        cgpa=8.5,
        marks_10=88.0,
        marks_12=82.0,
        active_backlogs=0,
    )
    s2 = Student(
        id=uuid4(),
        hashed_roll_no=hash_roll("STU002"),
        name="Taylor Brook",
        branch="ECE",
        batch=2026,
        cgpa=7.2,
        marks_10=75.0,
        marks_12=70.0,
        active_backlogs=1,
    )
    db.add_all([s1, s2])
    db.commit()
    return s1, s2


@pytest.fixture
def auth_client(db):
    identity = {"id": str(uuid4()), "role": "STUDENT", "email": "alex@university.edu", "student_id": None}
    app.dependency_overrides[get_db] = lambda: db
    app.dependency_overrides[get_current_user] = lambda: identity
    with TestClient(app) as client:
        yield client, identity
    app.dependency_overrides.clear()


# ── 1. Authentication & Ownership Isolation ───────────────────

def test_student_without_linked_profile_gets_403(auth_client):
    client, identity = auth_client
    identity["student_id"] = None
    res = client.get("/api/student/dashboard")
    assert res.status_code == 403
    assert "linked student profile" in res.json()["detail"].lower()


def test_student_with_nonexistent_profile_gets_404(auth_client):
    client, identity = auth_client
    identity["student_id"] = str(uuid4())
    res = client.get("/api/student/dashboard")
    assert res.status_code == 404


def test_student_cannot_access_tpc_or_admin(auth_client, student_data):
    s1, _ = student_data
    client, identity = auth_client
    identity["student_id"] = str(s1.id)

    assert client.get("/api/tpc/dashboard").status_code == 403
    assert client.get("/api/admin/audit").status_code == 403
    assert client.post("/api/companies", json={"company_name": "Test"}).status_code == 403


def test_student_me_and_dashboard(auth_client, student_data):
    s1, _ = student_data
    client, identity = auth_client
    identity["student_id"] = str(s1.id)

    res_me = client.get("/api/student/me")
    assert res_me.status_code == 200
    assert res_me.json()["name"] == "Alex River"
    assert res_me.json()["cgpa"] == 8.5

    res_dash = client.get("/api/student/dashboard")
    assert res_dash.status_code == 200
    data = res_dash.json()
    assert "tracks" in data
    assert "service" in data["tracks"]
    assert "product" in data["tracks"]
    assert "technical_readiness" in data
    assert "profile_completion" in data


# ── 2. Developer Profile CRUD ────────────────────────────────

def test_developer_profile_lifecycle(auth_client, student_data, db):
    s1, _ = student_data
    client, identity = auth_client
    identity["student_id"] = str(s1.id)

    # Initial check — no profile exists
    res = client.get("/api/student/developer-profile")
    assert res.status_code == 200
    assert res.json()["exists"] is False

    # Create/update handles
    update_data = {
        "leetcode_username": "alex_lc",
        "codeforces_handle": "alex_cf",
        "github_username": "alex_dev",
        "portfolio_url": "https://alex.dev",
    }
    res = client.put("/api/student/developer-profile", json=update_data)
    assert res.status_code == 200
    assert res.json()["leetcode_username"] == "alex_lc"
    assert res.json()["github_username"] == "alex_dev"
    assert res.json()["exists"] is True

    # Student cannot set institutional stats through developer profile
    profile = db.query(StudentDeveloperProfile).filter_by(student_id=s1.id).first()
    assert profile is not None
    assert profile.leetcode_username == "alex_lc"
    assert profile.leetcode_total_solved is None  # not set directly


# ── 3. Projects CRUD & Isolation ─────────────────────────────

def test_projects_crud_and_isolation(auth_client, student_data):
    s1, s2 = student_data
    client, identity = auth_client

    # Student 1 creates project
    identity["student_id"] = str(s1.id)
    proj_payload = {
        "title": "PlaceIQ Analytics",
        "description": "Placement diagnostic engine",
        "project_type": "FULL_STACK",
        "github_url": "https://github.com/alex/placeiq",
        "live_url": "https://placeiq.alex.dev",
        "tech_stack": ["React", "FastAPI", "PostgreSQL"],
    }
    res = client.post("/api/student/projects", json=proj_payload)
    assert res.status_code == 201
    proj_id = res.json()["id"]
    assert res.json()["title"] == "PlaceIQ Analytics"

    # Student 1 sees project
    res = client.get("/api/student/projects")
    assert res.status_code == 200
    assert len(res.json()) == 1

    # Student 2 cannot see Student 1's project
    identity["student_id"] = str(s2.id)
    res = client.get("/api/student/projects")
    assert res.status_code == 200
    assert len(res.json()) == 0

    # Student 2 cannot update Student 1's project
    res = client.put(f"/api/student/projects/{proj_id}", json={"title": "Hacked Title"})
    assert res.status_code == 404

    # Student 2 cannot delete Student 1's project
    res = client.delete(f"/api/student/projects/{proj_id}")
    assert res.status_code == 404

    # Student 1 updates own project
    identity["student_id"] = str(s1.id)
    res = client.put(f"/api/student/projects/{proj_id}", json={"title": "PlaceIQ Analytics Pro"})
    assert res.status_code == 200
    assert res.json()["title"] == "PlaceIQ Analytics Pro"

    # Student 1 deletes own project
    res = client.delete(f"/api/student/projects/{proj_id}")
    assert res.status_code == 200
    assert client.get("/api/student/projects").json() == []


# ── 4. Internships CRUD & Isolation ──────────────────────────

def test_internships_crud_and_isolation(auth_client, student_data):
    s1, s2 = student_data
    client, identity = auth_client

    identity["student_id"] = str(s1.id)
    intern_payload = {
        "company_name": "Tech Corp",
        "role": "Software Engineering Intern",
        "description": "Backend API development",
        "tech_stack": ["Python", "FastAPI"],
    }
    res = client.post("/api/student/internships", json=intern_payload)
    assert res.status_code == 201
    intern_id = res.json()["id"]

    # Student 1 lists internships
    assert len(client.get("/api/student/internships").json()) == 1

    # Student 2 cannot modify or delete
    identity["student_id"] = str(s2.id)
    assert len(client.get("/api/student/internships").json()) == 0
    assert client.put(f"/api/student/internships/{intern_id}", json={"company_name": "Other", "role": "Other"}).status_code == 404
    assert client.delete(f"/api/student/internships/{intern_id}").status_code == 404

    # Student 1 cleans up
    identity["student_id"] = str(s1.id)
    assert client.delete(f"/api/student/internships/{intern_id}").status_code == 200


# ── 5. Platform Sync Architecture ────────────────────────────

def test_platform_sync_mocked(auth_client, student_data, monkeypatch):
    s1, _ = student_data
    client, identity = auth_client
    identity["student_id"] = str(s1.id)

    # Sync before handles saved returns 400
    res = client.post("/api/student/platforms/sync")
    assert res.status_code == 400

    # Save handles
    client.put("/api/student/developer-profile", json={
        "leetcode_username": "alex_lc",
        "codeforces_handle": "alex_cf",
        "github_username": "alex_gh",
    })

    # Mock external platform fetchers returning model-attribute dictionaries
    from app.services.platforms import leetcode, codeforces, github

    async def mock_lc(username, *args, **kwargs):
        return {
            "leetcode_total_solved": 350,
            "leetcode_easy": 100,
            "leetcode_medium": 200,
            "leetcode_hard": 50,
            "leetcode_contest_rating": 1780.0,
            "leetcode_contests": 15,
        }

    async def mock_cf(handle, *args, **kwargs):
        return {
            "codeforces_rating": 1420,
            "codeforces_max_rating": 1450,
            "codeforces_rank": "specialist",
            "codeforces_max_rank": "specialist",
            "codeforces_contests": 5,
        }

    async def mock_gh(username, *args, **kwargs):
        return {
            "github_public_repos": 14,
            "github_followers": 12,
            "github_contributions_signal": 65.0,
        }

    monkeypatch.setattr(leetcode, "fetch_profile", mock_lc)
    monkeypatch.setattr(codeforces, "fetch_profile", mock_cf)
    monkeypatch.setattr(github, "fetch_profile", mock_gh)

    res = client.post("/api/student/platforms/sync")
    assert res.status_code == 200
    sync_results = res.json()["results"]
    assert sync_results["leetcode"]["status"] == "SUCCESS"
    assert sync_results["leetcode"]["source"] == "PUBLIC_GRAPHQL"
    assert sync_results["codeforces"]["status"] == "SUCCESS"
    assert sync_results["codeforces"]["source"] == "OFFICIAL_API"
    assert sync_results["codeforces"]["ownership_status"] == "SELF_DECLARED"
    assert sync_results["github"]["status"] == "SUCCESS"
    assert sync_results["github"]["source"] == "OFFICIAL_API"

    # Immediate second sync should be rejected with 429 Cooldown
    res_cooldown = client.post("/api/student/platforms/sync")
    assert res_cooldown.status_code == 429
    assert "cooldown" in res_cooldown.json()["detail"].lower()
    assert "retry-after" in res_cooldown.headers


# ── 6. Normalization & Readiness Indicators ──────────────────

def test_normalization_competitive_coding():
    # Empty
    assert competitive_coding_score(None)["status"] == "INCOMPLETE"

    # Only LeetCode
    data = {"leetcode_total_solved": 400, "leetcode_contest_rating": 1800.0}
    score_lc = competitive_coding_score(data)
    assert score_lc["status"] == "AVAILABLE"
    assert 0 <= score_lc["score"] <= 100

    # Both LeetCode and Codeforces
    data_both = {
        "leetcode_total_solved": 400,
        "leetcode_contest_rating": 1800.0,
        "codeforces_rating": 1500,
    }
    score_both = competitive_coding_score(data_both)
    assert score_both["status"] == "AVAILABLE"
    assert "leetcode" in score_both["platforms"]
    assert "codeforces" in score_both["platforms"]


def test_profile_completion_calculation():
    assert profile_completion(None)["percentage"] == 0
    profile = {
        "leetcode_username": "user",
        "github_username": "user",
    }
    comp = profile_completion(profile)
    assert comp["percentage"] == 50
    assert "LeetCode" in comp["connected"]
    assert "GitHub" in comp["connected"]
    assert "Codeforces" in comp["missing"]


def test_readiness_engines_isolation_and_components():
    # Service readiness with full data
    service = service_track.compute(
        eligibility_pct=85.0,
        student={"cgpa": 8.5, "marks_10": 85.0, "marks_12": 80.0, "active_backlogs": 0},
        skill_assessment={"aptitude_score": 78.0},
        oa_clearance_rate=75.0,
    )
    assert service["status"] == "HEURISTIC"
    assert service["score"] is not None
    assert service["confidence"] in ("HIGH", "MEDIUM")
    assert len(service["components"]) > 0

    # Product readiness with empty evidence returns UNAVAILABLE or PARTIAL and low confidence
    product_empty = product_track.compute(
        competitive_coding={"score": None},
        github_evidence={"score": None},
        projects=[],
        internships=[],
        skill_assessment=None,
        oa_clearance_rate=None,
    )
    assert product_empty["status"] in ("UNAVAILABLE", "PARTIAL")
    assert product_empty["confidence"] == "LOW"
    assert product_empty["evidence_coverage"] == 0.0

    # Technical readiness does NOT depend on 10th/12th marks
    tech = technical.compute(
        competitive_coding={"score": 75.0},
        github_evidence={"score": 60.0},
        projects=[{"title": "P1", "tech_stack": ["React"]}],
        internships=[],
        skill_assessment={"dsa_score": 80.0},
    )
    assert tech["status"] in ("HEURISTIC", "PARTIAL")
    assert tech["score"] is not None
    assert tech["evidence_coverage"] > 0
    assert any(c["name"] == "DSA / Competitive Coding" for c in tech["components"])


# ── 7. Detailed Platform Adapters & Sync Tests ───────────────

def test_platform_sync_per_platform_status_and_snapshots(auth_client, student_data, db, monkeypatch):
    s1, _ = student_data
    client, identity = auth_client
    identity["student_id"] = str(s1.id)

    # Save all 4 handles
    client.put("/api/student/developer-profile", json={
        "leetcode_username": "test_lc",
        "codeforces_handle": "test_cf",
        "codechef_username": "test_cc",
        "github_username": "test_gh",
    })

    from app.services.platforms import leetcode, codeforces, codechef, github

    # Mock CF returning rich data with summary
    async def mock_cf(handle, force_refresh=False):
        return {
            "codeforces_rating": 1284,
            "codeforces_max_rating": 1327,
            "codeforces_rank": "pupil",
            "codeforces_max_rank": "pupil",
            "codeforces_contests": 11,
            "codeforces_solved_count": 48,
            "summary": {
                "rating": 1284,
                "max_rating": 1327,
                "rank": "pupil",
                "rated_contests": 11,
            },
            "raw_data": {"user": {"handle": handle}},
        }

    # Mock LC returning rich data with summary
    async def mock_lc(username, force_refresh=False):
        return {
            "leetcode_total_solved": 421,
            "leetcode_easy": 130,
            "leetcode_medium": 250,
            "leetcode_hard": 41,
            "summary": {
                "total_solved": 421,
                "easy": 130,
                "medium": 250,
                "hard": 41,
            },
            "raw_data": {"ranking": 25000},
        }

    # Mock CC returning None (simulating unavailable community API)
    async def mock_cc(username, force_refresh=False):
        return None

    # Mock GH returning rich data with summary
    async def mock_gh(username, force_refresh=False):
        return {
            "github_public_repos": 14,
            "github_followers": 20,
            "github_contributions_signal": 75.0,
            "summary": {
                "public_repos": 14,
                "languages": ["Python", "JavaScript"],
            },
            "raw_data": {"languages": ["Python", "JavaScript"]},
        }

    monkeypatch.setattr(codeforces, "fetch_profile", mock_cf)
    monkeypatch.setattr(leetcode, "fetch_profile", mock_lc)
    monkeypatch.setattr(codechef, "fetch_profile", mock_cc)
    monkeypatch.setattr(github, "fetch_profile", mock_gh)

    res = client.post("/api/student/platforms/sync")
    assert res.status_code == 200
    results = res.json()["results"]

    # Verify per-platform status format matches expected contract
    assert results["codeforces"]["status"] == "SUCCESS"
    assert results["codeforces"]["rating"] == 1284
    assert results["codeforces"]["max_rating"] == 1327
    assert results["codeforces"]["rank"] == "pupil"
    assert results["codeforces"]["rated_contests"] == 11

    assert results["leetcode"]["status"] == "SUCCESS"
    assert results["leetcode"]["total_solved"] == 421
    assert results["leetcode"]["easy"] == 130
    assert results["leetcode"]["medium"] == 250
    assert results["leetcode"]["hard"] == 41

    assert results["codechef"]["status"] == "UNAVAILABLE"

    assert results["github"]["status"] == "SUCCESS"
    assert results["github"]["public_repos"] == 14
    assert "Python" in results["github"]["languages"]

    # Verify snapshots and sync_status are saved in database
    profile = db.query(StudentDeveloperProfile).filter_by(student_id=s1.id).first()
    assert profile.sync_status["codeforces"]["status"] == "SUCCESS"
    assert profile.sync_status["codechef"]["status"] == "UNAVAILABLE"
    assert "codeforces" in profile.raw_snapshot
    assert profile.last_synced_at is not None


def test_platform_partial_failure_does_not_abort_sync(auth_client, student_data, monkeypatch):
    s1, _ = student_data
    client, identity = auth_client
    identity["student_id"] = str(s1.id)

    client.put("/api/student/developer-profile", json={
        "leetcode_username": "alex_lc",
        "codeforces_handle": "alex_cf",
    })

    from app.services.platforms import leetcode, codeforces

    async def mock_failing_cf(handle, force_refresh=False):
        raise ConnectionError("CF API timeout")

    async def mock_working_lc(username, force_refresh=False):
        return {
            "leetcode_total_solved": 300,
            "leetcode_easy": 100,
            "leetcode_medium": 150,
            "leetcode_hard": 50,
            "summary": {"total_solved": 300},
        }

    monkeypatch.setattr(codeforces, "fetch_profile", mock_failing_cf)
    monkeypatch.setattr(leetcode, "fetch_profile", mock_working_lc)

    res = client.post("/api/student/platforms/sync")
    assert res.status_code == 200
    results = res.json()["results"]
    assert results["codeforces"]["status"] == "ERROR"
    assert "CF API timeout" in results["codeforces"]["message"]
    assert results["leetcode"]["status"] == "SUCCESS"
    assert results["leetcode"]["total_solved"] == 300


@pytest.mark.anyio
async def test_platform_caching_and_cache_clear():
    from app.services.platforms import codeforces, leetcode, codechef, github

    # Clear caches
    codeforces.clear_cache()
    leetcode.clear_cache()
    codechef.clear_cache()
    github.clear_cache()

    # Manually populate cache
    codeforces._CACHE["cached_user"] = (
        time.time() if "time" in globals() else 9999999999,
        {"codeforces_rating": 1500, "summary": {"rating": 1500}},
    )

    # Calling fetch_profile should return cached data immediately
    res = await codeforces.fetch_profile("cached_user")
    assert res is not None
    assert res["codeforces_rating"] == 1500

    # Clear single user
    codeforces.clear_cache("cached_user")
    assert "cached_user" not in codeforces._CACHE


def test_url_extractor_and_radar_skills(auth_client, student_data):
    from app.services.platforms.url_parser import extract_platform_handle

    # URL parsing validation
    assert extract_platform_handle("codeforces", "https://codeforces.com/profile/tourist/") == "tourist"
    assert extract_platform_handle("codeforces", "tourist") == "tourist"
    assert extract_platform_handle("leetcode", "https://leetcode.com/u/neal_wu/") == "neal_wu"
    assert extract_platform_handle("leetcode", "https://leetcode.com/neal_wu") == "neal_wu"
    assert extract_platform_handle("codechef", "https://www.codechef.com/users/gennady.korotkevich") == "gennady.korotkevich"
    assert extract_platform_handle("github", "https://github.com/torvalds/") == "torvalds"
    assert extract_platform_handle("github", "@torvalds") == "torvalds"

    # Dashboard radar_skills vector validation
    s1, _ = student_data
    client, identity = auth_client
    identity["student_id"] = str(s1.id)

    res = client.get("/api/student/dashboard")
    assert res.status_code == 200
    data = res.json()
    assert "radar_skills" in data
    radar = data["radar_skills"]
    assert len(radar) == 6
    axes = [r["axis"] for r in radar]
    assert "DSA / Competitive Coding" in axes
    assert "CS Fundamentals" in axes
    assert "Project Depth" in axes
    assert "Engineering Evidence" in axes
    assert "Assessment Performance" in axes
    assert "Academic Foundation" in axes
    for r in radar:
        assert "available" in r
        if r["available"]:
            assert 0.0 <= r["score"] <= 100.0
        else:
            assert r["score"] is None
            assert isinstance(r["label"], str) and len(r["label"]) > 0


def test_evidence_verification_workflow_and_scoring(auth_client, student_data):
    s1, _ = student_data
    client, identity = auth_client
    identity["student_id"] = str(s1.id)
    identity["role"] = "STUDENT"

    # 1. Student creates a project and an internship
    res_p = client.post("/api/student/projects", json={
        "title": "Distributed Task Queue",
        "description": "Built using FastAPI, Redis, PostgreSQL, and Docker with JWT authentication.",
        "project_type": "BACKEND",
        "github_url": "https://github.com/alex/task-queue",
        "live_url": "https://queue.alex.dev",
        "tech_stack": ["FastAPI", "Redis", "PostgreSQL", "Docker", "JWT"],
    })
    assert res_p.status_code == 201
    project_id = res_p.json()["id"]
    assert res_p.json()["verification_status"] == "UNVERIFIED"

    res_i = client.post("/api/student/internships", json={
        "company_name": "Acme Tech",
        "role": "Software Engineering Intern",
        "duration_months": 3.0,
        "description": "Worked on backend microservices and databases.",
        "tech_stack": ["Python", "Docker", "PostgreSQL"],
    })
    assert res_i.status_code == 201
    internship_id = res_i.json()["id"]
    assert res_i.json()["verification_status"] == "UNVERIFIED"

    # 2. Student cannot access TPC verification endpoint (403)
    res_hack = client.put(f"/api/tpc/students/{s1.id}/projects/{project_id}/verification", json={
        "status": "TPC_VERIFIED"
    })
    assert res_hack.status_code == 403

    # 3. TPC Coordinator reviews and verifies evidence
    identity["role"] = "TPC_COORDINATOR"
    res_ev = client.get(f"/api/tpc/students/{s1.id}/evidence")
    assert res_ev.status_code == 200
    assert len(res_ev.json()["projects"]) >= 1

    # Verify project
    res_v_proj = client.put(f"/api/tpc/students/{s1.id}/projects/{project_id}/verification", json={
        "status": "TPC_VERIFIED",
        "note": "Verified GitHub repo commits and deployment URL.",
        "complexity_score": 85.0,
    })
    assert res_v_proj.status_code == 200
    v_proj = res_v_proj.json()
    assert v_proj["verification_status"] == "TPC_VERIFIED"
    assert v_proj["verified"] is True
    assert v_proj["verified_by"] is not None
    assert v_proj["verification_note"] == "Verified GitHub repo commits and deployment URL."

    # Verify internship
    res_v_int = client.put(f"/api/tpc/students/{s1.id}/internships/{internship_id}/verification", json={
        "status": "VERIFIED",
        "note": "Offer letter and certificate checked.",
    })
    assert res_v_int.status_code == 200
    v_int = res_v_int.json()
    assert v_int["verification_status"] == "VERIFIED"

    # 4. Verification weighting tests
    from app.services.readiness.evidence_scoring import (
        score_projects_portfolio,
        score_internships_portfolio,
    )
    unverified_proj = [{
        "title": "Trivial Todo",
        "project_type": "FRONTEND",
        "tech_stack": ["HTML", "CSS"],
        "verification_status": "UNVERIFIED",
    }]
    verified_deep_proj = [{
        "title": "Distributed DB",
        "project_type": "SYSTEMS",
        "github_url": "https://github.com/...",
        "live_url": "https://...",
        "tech_stack": ["Go", "Raft", "Docker"],
        "verification_status": "TPC_VERIFIED",
        "complexity_score": 90.0,
    }]
    score_unverified = score_projects_portfolio(unverified_proj)
    score_verified = score_projects_portfolio(verified_deep_proj)
    assert score_verified > score_unverified * 2.0  # Verified deep project heavily outperforms unverified



