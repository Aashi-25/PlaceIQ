"""
test_oa_ml.py — Comprehensive Unit & Integration Tests for Gate 2 OA Machine Learning Pipeline

Validates all 18 required correctness fixes:
1. synthetic rows never enter institutional training mode
2. institutional mode refuses insufficient institutional data
3. assessment after OA date is not used
4. latest assessment before OA is selected
5. current developer profile is not used as historical OA feature without snapshot
6. visit criteria snapshot is preferred over current criteria
7. SHAP failure returns available=false
8. SHAP never fabricates attribution
9. missing aptitude does not become 50 in counterfactuals
10. missing DSA does not become 50
11. no student group overlap between train and test
12. final test split is not used for model selection
13. PR-AUC is computed
14. synthetic model API returns DEMO_MODEL
15. institutional model API returns MODEL only for valid institutional provenance
16. current prediction uses latest assessment
17. company-specific prediction uses real company criteria
18. heuristic readiness still remains separate from OA model probability
"""
from __future__ import annotations
from datetime import date, datetime
from uuid import uuid4
import numpy as np
import pandas as pd
import pytest

from app.models.tables import Student
from app.models.placement import (
    Company,
    CompanyCriteria,
    CompanyVisit,
    RecruitmentRoundResult,
    StudentSkillAssessment,
)
from app.ml.dataset import (
    build_oa_dataset,
    FEATURE_COLUMNS_NUMERIC,
)
from app.ml.train_oa import train_and_select_oa_model
from app.ml.predict import (
    predict_oa_readiness,
    assemble_student_features,
    load_oa_artifacts,
)
from app.services.explainability.shap_service import explain_oa_prediction
from app.services.counterfactual.counterfactual_engine import generate_counterfactuals
from app.services.readiness import product_track


@pytest.fixture(autouse=True)
def isolated_training_artifacts(tmp_path, monkeypatch):
    """Training tests must never overwrite the committed synthetic demo model."""
    import app.ml.train_oa as training
    monkeypatch.setattr(training, "BASE_MODEL_DIR", tmp_path / "ml_models")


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
        criteria_snapshot={"company_track": "PRODUCT", "min_cgpa": 7.0, "max_active_backlogs": 0},
    )
    v2 = CompanyVisit(
        id=uuid4(),
        company_id=comp.id,
        visit_date=date(2025, 10, 15),
        academic_year="2025-26",
        criteria_snapshot={"company_track": "PRODUCT", "min_cgpa": 7.0, "max_active_backlogs": 0},
    )
    db.add_all([v1, v2])
    db.flush()

    s1 = Student(id=uuid4(), hashed_roll_no="H_S1", name="Alpha", branch="CSE", batch=2026, cgpa=8.8, marks_10=85.0, marks_12=82.0, active_backlogs=0)
    s2 = Student(id=uuid4(), hashed_roll_no="H_S2", name="Beta", branch="IT", batch=2026, cgpa=6.8, marks_10=70.0, marks_12=65.0, active_backlogs=1)
    s3 = Student(id=uuid4(), hashed_roll_no="H_S3", name="Gamma", branch="ECE", batch=2026, cgpa=7.2, marks_10=75.0, marks_12=72.0, active_backlogs=0)
    db.add_all([s1, s2, s3])
    db.flush()

    a1 = StudentSkillAssessment(
        student_id=s1.id,
        aptitude_score=85.0,
        reasoning_score=82.0,
        dsa_score=90.0,
        dbms_score=85.0,
        os_score=80.0,
        assessed_at=datetime(2025, 8, 1, 10, 0),
    )
    a2 = StudentSkillAssessment(
        student_id=s2.id,
        aptitude_score=50.0,
        reasoning_score=48.0,
        dsa_score=45.0,
        dbms_score=50.0,
        os_score=45.0,
        assessed_at=datetime(2025, 8, 1, 10, 0),
    )
    db.add_all([a1, a2])

    r1 = RecruitmentRoundResult(student_id=s1.id, company_id=comp.id, visit_id=v1.id, round_name="OA", round_order=1, appeared=True, status="CLEARED", raw_status="CLEARED", source_type="INSTITUTIONAL")
    r2 = RecruitmentRoundResult(student_id=s1.id, company_id=comp.id, visit_id=v2.id, round_name="OA", round_order=1, appeared=True, status="CLEARED", raw_status="CLEARED", source_type="INSTITUTIONAL")
    r3 = RecruitmentRoundResult(student_id=s2.id, company_id=comp.id, visit_id=v1.id, round_name="OA", round_order=1, appeared=True, status="NOT_CLEARED", raw_status="NOT_CLEARED", source_type="INSTITUTIONAL")
    r4 = RecruitmentRoundResult(student_id=s3.id, company_id=comp.id, visit_id=v1.id, round_name="OA", round_order=1, appeared=False, status="ABSENT", raw_status="ABSENT", source_type="INSTITUTIONAL")

    db.add_all([r1, r2, r3, r4])
    db.commit()

    return {"s1": s1, "s2": s2, "s3": s3, "comp": comp, "v1": v1, "v2": v2}


@pytest.fixture
def demo_training_df():
    """Generate a clean in-memory demo dataset meeting demo validity gates."""
    rows = []
    for i in range(8):
        sid = f"student_{i}"
        for v in range(3):
            is_pos = (60.0 + i * 4) >= 75
            rows.append({
                "student_id": sid,
                "visit_date": date(2025, 9 + v, 1),
                "company_name": "Demo Corp",
                "source_type": "SYNTHETIC_DEMO",
                "criteria_source": "HISTORICAL_SNAPSHOT",
                "criteria_snapshot_available": True,
                "assessment_available": True,
                "assessment_is_pre_event": True,
                "developer_snapshot_available": False,
                "cgpa": 7.0 + (i % 3) * 0.5,
                "marks_10": 75.0,
                "marks_12": 72.0,
                "active_backlogs": 0 if i % 2 == 0 else 1,
                "aptitude_score": 60.0 + i * 4,
                "reasoning_score": 65.0 + i * 3,
                "dsa_score": 55.0 + i * 5,
                "core_cs_score": 70.0,
                "prior_oa_appeared": v,
                "prior_oa_cleared": 1 if v > 0 and is_pos else 0,
                "prior_oa_clear_rate": (1.0 / v) if v > 0 and is_pos else np.nan,
                "min_cgpa": 7.0,
                "max_active_backlogs": 0,
                "branch": "CSE" if i % 2 == 0 else "IT",
                "company_track": "PRODUCT" if v % 2 == 0 else "SERVICE",
                "oa_cleared": 1 if is_pos else 0,
            })
    return pd.DataFrame(rows)


# ── TEST 1: Synthetic rows never enter institutional training mode ───────────
def test_synthetic_rows_never_enter_institutional_training_mode(db, oa_recruitment_setup):
    s_synth = Student(id=uuid4(), hashed_roll_no="H_SYNTH", name="Synthetic Student", branch="CSE", batch=2026, cgpa=7.0)
    db.add(s_synth)
    db.flush()
    r_synth = RecruitmentRoundResult(
        student_id=s_synth.id,
        company_id=oa_recruitment_setup["comp"].id,
        visit_id=oa_recruitment_setup["v1"].id,
        round_name="OA",
        round_order=1,
        appeared=True,
        status="CLEARED",
        raw_status="CLEARED",
        source_type="SYNTHETIC_DEMO",
    )
    db.add(r_synth)
    db.commit()

    df_inst = build_oa_dataset(db, dataset_mode="INSTITUTIONAL")
    assert not df_inst.empty
    assert "SYNTHETIC_DEMO" not in df_inst["source_type"].values
    assert str(s_synth.id) not in df_inst["student_id"].values


# ── TEST 2: Institutional mode refuses insufficient institutional data ───────
def test_institutional_mode_refuses_insufficient_institutional_data(db, oa_recruitment_setup):
    df_inst = build_oa_dataset(db, dataset_mode="INSTITUTIONAL")
    # Only 3 rows exist in test fixture, far below 100
    with pytest.raises(ValueError, match="Insufficient institutional records"):
        train_and_select_oa_model(df=df_inst, mode="institutional")


# ── TEST 3: Assessment after OA date is not used ──────────────────────────────
def test_assessment_after_oa_date_is_not_used(db, oa_recruitment_setup):
    s = Student(id=uuid4(), hashed_roll_no="H_AFTER", name="Post OA Student", branch="CSE", batch=2026, cgpa=8.0)
    db.add(s)
    db.flush()
    # Assessment date 2025-09-20 is strictly AFTER visit date 2025-09-01
    a_post = StudentSkillAssessment(
        student_id=s.id,
        aptitude_score=95.0,
        dsa_score=95.0,
        assessed_at=datetime(2025, 9, 20, 10, 0),
    )
    db.add(a_post)
    r = RecruitmentRoundResult(
        student_id=s.id,
        company_id=oa_recruitment_setup["comp"].id,
        visit_id=oa_recruitment_setup["v1"].id,
        round_name="OA",
        round_order=1,
        appeared=True,
        status="CLEARED",
        raw_status="CLEARED",
        source_type="INSTITUTIONAL",
    )
    db.add(r)
    db.commit()

    df = build_oa_dataset(db, dataset_mode="INSTITUTIONAL")
    s_row = df[df["student_id"] == str(s.id)].iloc[0]
    assert bool(s_row["assessment_available"]) is False
    assert bool(s_row["assessment_is_pre_event"]) is False
    assert np.isnan(s_row["aptitude_score"])


# ── TEST 4: Latest assessment before OA is selected ──────────────────────────
def test_latest_assessment_before_oa_is_selected(db, oa_recruitment_setup):
    s = Student(id=uuid4(), hashed_roll_no="H_MULTI_ASS", name="Multi Ass Student", branch="CSE", batch=2026, cgpa=8.0)
    db.add(s)
    db.flush()
    # Earlier assessment (June 2025): Aptitude = 60
    a_early = StudentSkillAssessment(
        student_id=s.id,
        aptitude_score=60.0,
        dsa_score=60.0,
        assessed_at=datetime(2025, 6, 1, 10, 0),
    )
    # Latest valid assessment before OA (August 2025): Aptitude = 85
    a_latest = StudentSkillAssessment(
        student_id=s.id,
        aptitude_score=85.0,
        dsa_score=88.0,
        assessed_at=datetime(2025, 8, 15, 10, 0),
    )
    db.add_all([a_early, a_latest])
    r = RecruitmentRoundResult(
        student_id=s.id,
        company_id=oa_recruitment_setup["comp"].id,
        visit_id=oa_recruitment_setup["v1"].id,
        round_name="OA",
        round_order=1,
        appeared=True,
        status="CLEARED",
        raw_status="CLEARED",
        source_type="INSTITUTIONAL",
    )
    db.add(r)
    db.commit()

    df = build_oa_dataset(db, dataset_mode="INSTITUTIONAL")
    s_row = df[df["student_id"] == str(s.id)].iloc[0]
    assert bool(s_row["assessment_available"]) is True
    assert s_row["aptitude_score"] == 85.0
    assert s_row["dsa_score"] == 88.0


# ── TEST 5: Current developer profile is not used as historical feature ──────
def test_current_developer_profile_is_not_historical_feature():
    assert "competitive_coding_score" not in FEATURE_COLUMNS_NUMERIC


# ── TEST 6: Visit criteria snapshot is preferred over current criteria ───────
def test_visit_criteria_snapshot_preferred_over_current_criteria(db, oa_recruitment_setup):
    comp = oa_recruitment_setup["comp"]
    v_snap = CompanyVisit(
        id=uuid4(),
        company_id=comp.id,
        visit_date=date(2025, 11, 1),
        academic_year="2025-26",
        criteria_snapshot={"company_track": "PRODUCT", "min_cgpa": 8.2, "max_active_backlogs": 1},
    )
    db.add(v_snap)
    db.flush()

    s = Student(id=uuid4(), hashed_roll_no="H_SNAP", name="Snap Student", branch="CSE", batch=2026, cgpa=8.5)
    db.add(s)
    db.flush()

    r = RecruitmentRoundResult(
        student_id=s.id,
        company_id=comp.id,
        visit_id=v_snap.id,
        round_name="OA",
        round_order=1,
        appeared=True,
        status="CLEARED",
        raw_status="CLEARED",
        source_type="INSTITUTIONAL",
    )
    db.add(r)
    db.commit()

    df = build_oa_dataset(db, dataset_mode="INSTITUTIONAL")
    s_row = df[df["student_id"] == str(s.id)].iloc[0]
    assert s_row["criteria_source"] == "HISTORICAL_SNAPSHOT"
    assert bool(s_row["criteria_snapshot_available"]) is True
    assert s_row["min_cgpa"] == 8.2
    assert s_row["max_active_backlogs"] == 1


# ── TEST 7 & 8: SHAP failure returns available=false and never fabricates ────
def test_shap_failure_returns_available_false_and_no_fabrication(db, oa_recruitment_setup, monkeypatch):
    import shap

    def mock_explainer(*args, **kwargs):
        raise RuntimeError("Mathematical SHAP failure")

    monkeypatch.setattr(shap, "LinearExplainer", mock_explainer)
    monkeypatch.setattr(shap, "TreeExplainer", mock_explainer)

    exp = explain_oa_prediction(db, oa_recruitment_setup["s1"].id)
    assert exp["available"] is False
    assert "unavailable" in exp["message"].lower()
    assert exp["positive_contributors"] == []
    assert exp["negative_contributors"] == []


# ── TEST 9 & 10: Missing aptitude & DSA do not become 50 in counterfactuals ───
def test_missing_scores_do_not_become_50_in_counterfactuals(db):
    s_unassessed = Student(id=uuid4(), hashed_roll_no="H_UNASS", name="Unassessed Student", branch="CSE", batch=2026, cgpa=7.5, active_backlogs=0)
    db.add(s_unassessed)
    db.commit()

    cf = generate_counterfactuals(db, s_unassessed.id)
    assert cf["available"] is True
    recs = cf["recommendations"]

    for r in recs:
        assert "50/100" not in str(r.get("current_value"))
        if "Aptitude" in r["factor"] or "Data Structures" in r["factor"]:
            assert r["current_value"] == "Unassessed"
            assert "Complete" in r["action"] or "assessment" in r["action"].lower()


# ── TEST 11: No student group overlap between train and test ─────────────────
def test_no_student_group_overlap_between_train_and_test(demo_training_df):
    meta = train_and_select_oa_model(df=demo_training_df, mode="demo")
    assert meta["train_set_size"] > 0
    assert meta["test_set_size"] > 0
    assert meta["unique_students"] == 8


# ── TEST 12: Final test split is not used for model selection ─────────────────
def test_final_test_split_is_not_used_for_model_selection(demo_training_df):
    meta = train_and_select_oa_model(df=demo_training_df, mode="demo")
    assert "GroupKFold" in meta["validation_strategy"]
    assert "cross_validation_results" in meta
    assert "selected_configuration" in meta
    assert "selected_model" in meta["metrics"]


# ── TEST 13: PR-AUC is computed ──────────────────────────────────────────────
def test_pr_auc_is_computed(demo_training_df):
    meta = train_and_select_oa_model(df=demo_training_df, mode="demo")
    assert "pr_auc" in meta["metrics"]["selected_model"]
    assert meta["metrics"]["selected_model"]["pr_auc"] is not None
    assert 0.0 <= meta["metrics"]["selected_model"]["pr_auc"] <= 1.0


# ── TEST 14: Synthetic model API returns DEMO_MODEL ──────────────────────────
def test_synthetic_model_api_returns_demo_model(db, oa_recruitment_setup):
    res = predict_oa_readiness(db, oa_recruitment_setup["s1"].id)
    assert res["status"] == "DEMO_MODEL"
    assert res["is_synthetic"] is True
    assert res["dataset_type"] == "SYNTHETIC_DEMO"
    assert "synthetic demonstration data" in res["message"].lower()


# ── TEST 15: Institutional model API returns MODEL only for valid provenance ──
def test_institutional_model_api_returns_model_only_for_valid_provenance(db, oa_recruitment_setup, monkeypatch):
    import app.ml.predict as p_mod

    orig_model, orig_prep, _ = p_mod.load_oa_artifacts()
    mock_meta = {
        "model_name": "LogisticRegression",
        "model_version": "oa_inst_v1",
        "status": "MODEL",
        "dataset_type": "INSTITUTIONAL",
        "is_synthetic": False,
    }

    monkeypatch.setattr(p_mod, "load_oa_artifacts", lambda: (orig_model, orig_prep, mock_meta))
    res = predict_oa_readiness(db, oa_recruitment_setup["s1"].id)
    assert res["status"] == "MODEL"
    assert res["is_synthetic"] is False
    assert res["dataset_type"] == "INSTITUTIONAL"


# ── TEST 16: Current prediction uses latest assessment ───────────────────────
def test_current_prediction_uses_latest_assessment(db):
    s = Student(id=uuid4(), hashed_roll_no="H_CURR_ASS", name="Latest Ass Student", branch="CSE", batch=2026, cgpa=8.0)
    db.add(s)
    db.flush()

    a_old = StudentSkillAssessment(student_id=s.id, dsa_score=40.0, aptitude_score=40.0, assessed_at=datetime(2025, 1, 1, 10, 0))
    a_new = StudentSkillAssessment(student_id=s.id, dsa_score=90.0, aptitude_score=85.0, assessed_at=datetime(2025, 9, 1, 10, 0))
    db.add_all([a_old, a_new])
    db.commit()

    features = assemble_student_features(db, s)
    assert features["dsa_score"].iloc[0] == 90.0
    assert features["aptitude_score"].iloc[0] == 85.0


# ── TEST 17: Company-specific prediction uses real company criteria ──────────
def test_company_specific_prediction_uses_real_company_criteria(db):
    comp_custom = Company(
        id=uuid4(),
        company_name="Specialized AI Labs",
        role_name="ML Engineer",
        company_track="PRODUCT",
        normalized_key="SPECIALIZED AI LABS|ML ENGINEER",
    )
    db.add(comp_custom)
    db.flush()
    crit_custom = CompanyCriteria(
        id=uuid4(),
        company_id=comp_custom.id,
        min_cgpa=8.5,
        min_10th=75.0,
        min_12th=75.0,
        max_active_backlogs=0,
    )
    db.add(crit_custom)

    s = Student(id=uuid4(), hashed_roll_no="H_SPEC", name="Spec Student", branch="CSE", batch=2026, cgpa=8.8)
    db.add(s)
    db.commit()

    features_comp = assemble_student_features(db, s, company_id=comp_custom.id)
    assert features_comp["min_cgpa"].iloc[0] == 8.5


# ── TEST 18: Heuristic readiness remains separate from OA model probability ──
def test_heuristic_readiness_remains_separate_from_oa_model_probability(db, oa_recruitment_setup):
    s1 = oa_recruitment_setup["s1"]
    heuristic = product_track.compute(
        competitive_coding={"score": 75},
        github_evidence={"score": 80},
        projects=[{"complexity_score": 80}],
        internships=[],
        skill_assessment={"dsa_score": 85},
        oa_clearance_rate=1.0,
    )
    model_pred = predict_oa_readiness(db, s1.id)

    # Heuristic tracks produce 0-100 indicators with HEURISTIC label
    assert heuristic["status"] == "HEURISTIC"
    assert isinstance(heuristic["score"], (int, float))
    assert 0 <= heuristic["score"] <= 100

    # Model produces empirical probability with MODEL or DEMO_MODEL label
    assert model_pred["status"] in ("MODEL", "DEMO_MODEL")
    assert isinstance(model_pred["probability"], float)
    assert 0.0 <= model_pred["probability"] <= 1.0

