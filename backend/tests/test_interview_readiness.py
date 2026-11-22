"""
test_interview_readiness.py — Tests for Feature 5: Technical Interview Readiness Index.

Design validates the Option A+C approach:
  - Different input features from OA model (projects, internships, GitHub)
  - Transparent weighted index, not ML probability
  - Correct band assignment
  - Factor contributions sum correctly
  - Gaps are correctly identified and prioritized
  - API endpoints return correct structure
"""
from __future__ import annotations

import pytest
from uuid import uuid4
from fastapi.testclient import TestClient

from app.services.readiness.interview_readiness import (
    compute_interview_readiness,
    _compute_project_depth,
    _compute_tech_breadth,
    _compute_internship_signal,
    _compute_github_recency,
    _compute_competitive_coding,
    BANDS,
    FACTOR_TARGETS,
)


# ─── Fixtures ─────────────────────────────────────────────────────────────────

FULL_SKILLS = {
    "dsa_score": 80,
    "system_design_score": 75,
    "oop_score": 70,
    "dbms_score": 68,
    "os_score": 65,
    "cn_score": 60,
}

WEAK_SKILLS = {
    "dsa_score": 30,
    "system_design_score": 25,
    "oop_score": 35,
    "dbms_score": 28,
    "os_score": 20,
    "cn_score": 22,
}

VERIFIED_PROJECT = {
    "verification_status": "TPC_VERIFIED",
    "complexity_score": 85.0,
    "tech_stack": ["react", "fastapi", "postgresql", "docker", "jwt"],
}

UNVERIFIED_PROJECT = {
    "verification_status": "UNVERIFIED",
    "complexity_score": 50.0,
    "tech_stack": ["html", "css", "javascript"],
}

VERIFIED_INTERNSHIP = {
    "verification_status": "VERIFIED",
    "duration_months": 3.0,
    "tech_stack": ["python", "django", "aws"],
}

ACTIVE_DEV_PROFILE = {
    "github_username": "testuser",
    "github_contributions_signal": 80.0,
    "leetcode_total_solved": 250,
    "leetcode_contest_rating": 1600.0,
    "codeforces_rating": 1300,
}


# ─── Unit: Layer 2 — Project Depth ───────────────────────────────────────────

class TestProjectDepth:
    def test_no_projects_scores_zero(self):
        assert _compute_project_depth([]) == 0.0

    def test_verified_project_scores_higher_than_unverified(self):
        verified = _compute_project_depth([VERIFIED_PROJECT])
        unverified = _compute_project_depth([UNVERIFIED_PROJECT])
        assert verified > unverified

    def test_complexity_affects_score(self):
        low = _compute_project_depth([{**VERIFIED_PROJECT, "complexity_score": 20.0}])
        high = _compute_project_depth([{**VERIFIED_PROJECT, "complexity_score": 95.0}])
        assert high > low

    def test_top_3_projects_capped(self):
        # 10 mediocre projects should not outperform 1 great verified project
        many = [{"verification_status": "UNVERIFIED", "complexity_score": 30, "tech_stack": []}] * 10
        one_great = [{"verification_status": "TPC_VERIFIED", "complexity_score": 95, "tech_stack": []}]
        many_score = _compute_project_depth(many)
        one_score = _compute_project_depth(one_great)
        assert one_score > many_score

    def test_rejected_project_contributes_nothing(self):
        rejected = [{"verification_status": "REJECTED", "complexity_score": 100.0, "tech_stack": []}]
        assert _compute_project_depth(rejected) == 0.0

    def test_auto_verified_between_tpc_and_unverified(self):
        tpc = _compute_project_depth([{**VERIFIED_PROJECT, "verification_status": "TPC_VERIFIED"}])
        auto = _compute_project_depth([{**VERIFIED_PROJECT, "verification_status": "AUTO_VERIFIED"}])
        unv = _compute_project_depth([{**VERIFIED_PROJECT, "verification_status": "UNVERIFIED"}])
        assert tpc > auto > unv


# ─── Unit: Layer 2 — Tech Breadth ─────────────────────────────────────────────

class TestTechBreadth:
    def test_no_tech_scores_zero(self):
        assert _compute_tech_breadth([], []) == 0.0

    def test_more_categories_means_higher_score(self):
        narrow = [{"tech_stack": ["react", "vue"], "verification_status": "UNVERIFIED", "complexity_score": 50}]
        wide = [{"tech_stack": ["react", "fastapi", "postgresql", "docker", "pytorch"], "verification_status": "UNVERIFIED", "complexity_score": 50}]
        assert _compute_tech_breadth(wide, []) > _compute_tech_breadth(narrow, [])

    def test_internship_tech_counts_toward_breadth(self):
        project = [{"tech_stack": ["react"], "verification_status": "UNVERIFIED", "complexity_score": 50}]
        internship = [{"tech_stack": ["docker", "aws"], "verification_status": "VERIFIED", "duration_months": 2}]
        score_with = _compute_tech_breadth(project, internship)
        score_without = _compute_tech_breadth(project, [])
        assert score_with >= score_without

    def test_five_categories_gives_full_score(self):
        # frontend, backend, database, devops, ai_ml = 5 categories
        projects = [{"tech_stack": ["react", "fastapi", "postgresql", "docker", "pytorch"],
                     "verification_status": "UNVERIFIED", "complexity_score": 50}]
        score = _compute_tech_breadth(projects, [])
        assert score == 100.0

    def test_case_insensitive(self):
        p1 = [{"tech_stack": ["React", "FastAPI"], "verification_status": "UNVERIFIED", "complexity_score": 50}]
        p2 = [{"tech_stack": ["react", "fastapi"], "verification_status": "UNVERIFIED", "complexity_score": 50}]
        assert _compute_tech_breadth(p1, []) == _compute_tech_breadth(p2, [])


# ─── Unit: Layer 2 — Internship Signal ───────────────────────────────────────

class TestInternshipSignal:
    def test_no_internship_scores_zero(self):
        assert _compute_internship_signal([]) == 0.0

    def test_verified_longer_internship_scores_highest(self):
        long_verified = _compute_internship_signal([{"verification_status": "VERIFIED", "duration_months": 6}])
        short_unverified = _compute_internship_signal([{"verification_status": "UNVERIFIED", "duration_months": 1}])
        assert long_verified > short_unverified

    def test_rejected_internship_scores_zero(self):
        score = _compute_internship_signal([{"verification_status": "REJECTED", "duration_months": 6}])
        assert score == 0.0

    def test_duration_matters(self):
        one_month = _compute_internship_signal([{"verification_status": "VERIFIED", "duration_months": 1}])
        three_months = _compute_internship_signal([{"verification_status": "VERIFIED", "duration_months": 3}])
        six_months = _compute_internship_signal([{"verification_status": "VERIFIED", "duration_months": 6}])
        assert six_months > three_months > one_month

    def test_best_internship_used(self):
        internships = [
            {"verification_status": "REJECTED", "duration_months": 6},
            {"verification_status": "VERIFIED", "duration_months": 3},
        ]
        score = _compute_internship_signal(internships)
        # Should use the VERIFIED one
        assert score > 0


# ─── Unit: Layer 3 — GitHub Recency ──────────────────────────────────────────

class TestGithubRecency:
    def test_no_profile_scores_zero(self):
        assert _compute_github_recency(None) == 0.0

    def test_empty_profile_scores_zero(self):
        assert _compute_github_recency({}) == 0.0

    def test_contributions_signal_used(self):
        score = _compute_github_recency({"github_contributions_signal": 75.0})
        assert score == 75.0

    def test_having_username_gives_baseline(self):
        score = _compute_github_recency({"github_username": "user123"})
        assert score == 20.0

    def test_contributions_capped_at_100(self):
        score = _compute_github_recency({"github_contributions_signal": 150.0})
        assert score == 100.0


# ─── Unit: Layer 3 — Competitive Coding ──────────────────────────────────────

class TestCompetitiveCoding:
    def test_no_profile_scores_zero(self):
        assert _compute_competitive_coding(None) == 0.0

    def test_empty_profile_scores_zero(self):
        assert _compute_competitive_coding({}) == 0.0

    def test_more_leetcode_solved_scores_higher(self):
        beginner = _compute_competitive_coding({"leetcode_total_solved": 30})
        advanced = _compute_competitive_coding({"leetcode_total_solved": 300})
        assert advanced > beginner

    def test_codeforces_rating_adds_score(self):
        no_cf = _compute_competitive_coding({"leetcode_total_solved": 100})
        with_cf = _compute_competitive_coding({"leetcode_total_solved": 100, "codeforces_rating": 1400})
        assert with_cf > no_cf

    def test_score_capped_at_100(self):
        elite = _compute_competitive_coding({
            "leetcode_total_solved": 500,
            "leetcode_contest_rating": 2200.0,
            "codeforces_rating": 2000,
        })
        assert elite <= 100.0


# ─── Unit: compute_interview_readiness (full pipeline) ───────────────────────

class TestComputeInterviewReadiness:
    def test_returns_required_keys(self):
        result = compute_interview_readiness(None, [], [], None)
        required = ["score", "band", "band_message", "coverage_pct", "layer_breakdown",
                    "factor_contributions", "gaps", "recommendations", "interpretation", "disclaimer"]
        for key in required:
            assert key in result, f"Missing key: {key}"

    def test_no_data_gives_low_band(self):
        result = compute_interview_readiness(None, [], [], None)
        assert result["band"] == "LOW"
        assert result["score"] < 50

    def test_full_data_gives_high_band(self):
        result = compute_interview_readiness(
            skill_assessment=FULL_SKILLS,
            projects=[VERIFIED_PROJECT],
            internships=[VERIFIED_INTERNSHIP],
            dev_profile=ACTIVE_DEV_PROFILE,
        )
        assert result["band"] in ("STRONG", "HIGH")
        assert result["score"] >= 65

    def test_weak_skills_gives_lower_score_than_strong(self):
        strong = compute_interview_readiness(FULL_SKILLS, [VERIFIED_PROJECT], [VERIFIED_INTERNSHIP], ACTIVE_DEV_PROFILE)
        weak = compute_interview_readiness(WEAK_SKILLS, [], [], None)
        assert strong["score"] > weak["score"]

    def test_layer_breakdown_weights_sum_to_100(self):
        result = compute_interview_readiness(FULL_SKILLS, [VERIFIED_PROJECT], [VERIFIED_INTERNSHIP], ACTIVE_DEV_PROFILE)
        total_weight = sum(
            layer["weight_pct"]
            for layer in result["layer_breakdown"].values()
        )
        assert total_weight == 100

    def test_factor_contributions_has_all_11_factors(self):
        result = compute_interview_readiness(FULL_SKILLS, [VERIFIED_PROJECT], [VERIFIED_INTERNSHIP], ACTIVE_DEV_PROFILE)
        # 6 skill + 3 evidence + 2 activity = 11
        assert len(result["factor_contributions"]) == 11

    def test_gaps_are_below_target(self):
        result = compute_interview_readiness(WEAK_SKILLS, [], [], None)
        for gap in result["gaps"]:
            assert gap["current"] < gap["target"], f"{gap['factor']}: {gap['current']} should be < {gap['target']}"

    def test_gaps_sorted_by_most_negative_contribution(self):
        result = compute_interview_readiness(WEAK_SKILLS, [], [], None)
        contributions = [g["contribution"] for g in result["gaps"]]
        assert contributions == sorted(contributions)  # ascending = most negative first

    def test_recommendations_match_gaps(self):
        result = compute_interview_readiness(WEAK_SKILLS, [], [], None)
        assert len(result["recommendations"]) > 0
        for rec in result["recommendations"]:
            assert "action" in rec
            assert "detail" in rec
            assert "timeline" in rec

    def test_score_range_always_0_to_100(self):
        # Extreme cases
        perfect = compute_interview_readiness(
            {k: 100.0 for k in ["dsa_score","system_design_score","oop_score","dbms_score","os_score","cn_score"]},
            [{"verification_status": "TPC_VERIFIED", "complexity_score": 100, "tech_stack": ["react","fastapi","postgresql","docker","pytorch"]}],
            [{"verification_status": "VERIFIED", "duration_months": 12, "tech_stack": []}],
            {"github_contributions_signal": 100.0, "leetcode_total_solved": 500, "codeforces_rating": 2000},
        )
        zero = compute_interview_readiness(None, [], [], None)
        assert 0.0 <= zero["score"] <= 100.0
        assert 0.0 <= perfect["score"] <= 100.0

    def test_project_evidence_differentiates_from_oa_model(self):
        """
        Key correctness test: a student with 0 projects scores lower than
        an identical student with verified projects, even with the same skill scores.
        This would NOT be true for the OA model (which ignores project data).
        """
        no_projects = compute_interview_readiness(FULL_SKILLS, [], [], None)
        with_projects = compute_interview_readiness(FULL_SKILLS, [VERIFIED_PROJECT], [], None)
        assert with_projects["score"] > no_projects["score"], (
            "Project evidence must differentiate this model from the OA predictor"
        )

    def test_disclaimer_present(self):
        result = compute_interview_readiness(None, [], [], None)
        assert "does not predict interview outcomes" in result["disclaimer"].lower() or \
               "does not predict" in result["disclaimer"].lower()

    def test_coverage_pct_increases_with_more_data(self):
        no_data   = compute_interview_readiness(None, [], [], None)
        some_data = compute_interview_readiness(FULL_SKILLS, [VERIFIED_PROJECT], [], None)
        full_data = compute_interview_readiness(FULL_SKILLS, [VERIFIED_PROJECT], [VERIFIED_INTERNSHIP], ACTIVE_DEV_PROFILE)
        assert full_data["coverage_pct"] >= some_data["coverage_pct"] >= no_data["coverage_pct"]


# ─── Integration: API endpoints ───────────────────────────────────────────────

@pytest.fixture
def sample_student(db):
    """Seed a student with skills, project, and internship without overriding auth."""
    from app.models.tables import Student
    from app.models.placement import (
        Profile, StudentSkillAssessment, StudentProject, StudentInternship
    )
    from app.services.ingestion import hash_roll
    from uuid import uuid4
    from datetime import date

    # Create student
    student = Student(
        id=uuid4(),
        hashed_roll_no=hash_roll(f"INTERVIEW_TEST_{uuid4().hex[:6]}"),
        name="Priya Reddy",
        branch="CSE",
        batch=2026,
        cgpa=8.5,
        marks_10=88.0,
        marks_12=82.0,
        active_backlogs=0,
    )
    db.add(student)
    db.commit()
    db.refresh(student)

    # Skill assessment
    db.add(StudentSkillAssessment(
        id=uuid4(),
        student_id=student.id,
        dsa_score=78.0,
        system_design_score=65.0,
        oop_score=72.0,
        dbms_score=68.0,
        os_score=55.0,
        cn_score=50.0,
        aptitude_score=75.0,
        reasoning_score=70.0,
    ))

    # Verified project
    db.add(StudentProject(
        id=uuid4(),
        student_id=student.id,
        title="Campus Placement Portal",
        description="Full-stack portal",
        tech_stack=["react", "fastapi", "postgresql", "docker"],
        verification_status="TPC_VERIFIED",
        complexity_score=80.0,
        verified=True,
    ))

    # Internship
    db.add(StudentInternship(
        id=uuid4(),
        student_id=student.id,
        company_name="TechCorp",
        role="Backend Intern",
        start_date=date(2025, 5, 1),
        end_date=date(2025, 7, 31),
        duration_months=3.0,
        tech_stack=["python", "django"],
        verification_status="VERIFIED",
    ))

    # Profile for auth
    profile = Profile(
        id=uuid4(),
        email="priya@test.com",
        role="STUDENT",
        student_id=student.id,
    )
    db.add(profile)
    db.commit()
    return student, profile


@pytest.fixture
def api_client_with_student(db, sample_student):
    """TestClient faking auth as the sample student."""
    from fastapi.testclient import TestClient
    from app.db import get_db
    from app.auth import get_current_user
    from app.main import app

    student, profile = sample_student

    def fake_student_user():
        return {
            "id": str(profile.id),
            "email": "priya@test.com",
            "role": "STUDENT",
            "student_id": str(student.id),
        }

    app.dependency_overrides[get_db] = lambda: db
    app.dependency_overrides[get_current_user] = fake_student_user
    client = TestClient(app, raise_server_exceptions=True)
    yield client, student
    app.dependency_overrides.clear()


@pytest.fixture
def api_client_admin(db):
    from fastapi.testclient import TestClient
    from app.db import get_db
    from app.auth import get_current_user
    from app.main import app

    def fake_admin():
        return {"id": str(uuid4()), "email": "admin@test.com", "role": "ADMIN"}

    app.dependency_overrides[get_db] = lambda: db
    app.dependency_overrides[get_current_user] = fake_admin
    client = TestClient(app, raise_server_exceptions=True)
    yield client
    app.dependency_overrides.clear()


class TestInterviewReadinessStudentEndpoint:
    def test_returns_200_with_correct_structure(self, api_client_with_student):
        client, student = api_client_with_student
        resp = client.get("/api/student/interview-readiness")
        assert resp.status_code == 200
        data = resp.json()
        assert "score" in data
        assert "band" in data
        assert "layer_breakdown" in data
        assert "gaps" in data
        assert "recommendations" in data

    def test_score_in_valid_range(self, api_client_with_student):
        client, _ = api_client_with_student
        resp = client.get("/api/student/interview-readiness")
        data = resp.json()
        assert 0 <= data["score"] <= 100

    def test_band_is_valid(self, api_client_with_student):
        client, _ = api_client_with_student
        resp = client.get("/api/student/interview-readiness")
        data = resp.json()
        assert data["band"] in ("STRONG", "HIGH", "MODERATE", "LOW")

    def test_student_with_data_scores_above_threshold(self, api_client_with_student):
        """Student with skills + verified project + internship should score above MODERATE."""
        client, _ = api_client_with_student
        resp = client.get("/api/student/interview-readiness")
        data = resp.json()
        assert data["score"] >= 50, f"Expected ≥50 for well-prepared student, got {data['score']}"

    def test_disclaimer_present_in_response(self, api_client_with_student):
        client, _ = api_client_with_student
        resp = client.get("/api/student/interview-readiness")
        data = resp.json()
        assert "disclaimer" in data
        assert len(data["disclaimer"]) > 20


class TestTpcInterviewReadinessEndpoint:
    def test_tpc_can_view_student_readiness(self, api_client_admin, sample_student):
        student, _ = sample_student
        resp = api_client_admin.get(f"/api/tpc/students/{student.id}/interview-readiness")
        assert resp.status_code == 200
        data = resp.json()
        assert "score" in data
        assert data["student_id"] == str(student.id)
        assert data["student_name"] == "Priya Reddy"

    def test_nonexistent_student_returns_404(self, api_client_admin):
        fake_id = uuid4()
        resp = api_client_admin.get(f"/api/tpc/students/{fake_id}/interview-readiness")
        assert resp.status_code == 404


class TestBatchInterviewReadinessEndpoint:
    def test_batch_endpoint_returns_list(self, api_client_admin):
        resp = api_client_admin.get("/api/admin/interview-readiness/batch")
        assert resp.status_code == 200
        data = resp.json()
        assert "students" in data
        assert "total" in data
        assert isinstance(data["students"], list)

    def test_batch_sorted_by_score_descending(self, api_client_admin, sample_student):
        resp = api_client_admin.get("/api/admin/interview-readiness/batch")
        data = resp.json()
        scores = [s["score"] for s in data["students"]]
        assert scores == sorted(scores, reverse=True)

    def test_min_score_filter(self, api_client_admin):
        resp = api_client_admin.get("/api/admin/interview-readiness/batch?min_score=99.0")
        data = resp.json()
        for s in data["students"]:
            assert s["score"] >= 99.0
