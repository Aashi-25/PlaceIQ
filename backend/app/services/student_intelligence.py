"""Shared heuristic readiness and Gate-2 OA intelligence for students and staff.

Eligibility stays deterministic. Readiness indicators are heuristic; the model
estimates OA clearance only, never final placement.
"""
import logging
from app.models.placement import (
    StudentDeveloperProfile, StudentProject, StudentInternship,
    StudentSkillAssessment, RecruitmentRoundResult,
)
from app.services.platforms.normalization import (
    competitive_coding_score, github_evidence_score, profile_completion,
)
from app.services.readiness import service_track, product_track, technical
from app.ml.predict import predict_oa_readiness
from app.services.explainability.shap_service import explain_oa_prediction
from app.services.counterfactual.counterfactual_engine import generate_counterfactuals

logger = logging.getLogger(__name__)


def student_dict(student):
    return {"id": str(student.id), **{key: getattr(student, key) for key in
        ("name", "branch", "batch", "cgpa", "marks_10", "marks_12", "active_backlogs")}}


def build_oa_intelligence(db, student, target_track="PRODUCT", company_id=None):
    """Reuse existing OA inference, provenance, SHAP and bounded simulations."""
    prediction = predict_oa_readiness(db, student.id, target_track=target_track, company_id=company_id)
    if prediction.get("status") in ("MODEL", "DEMO_MODEL"):
        try:
            prediction["explanation"] = explain_oa_prediction(
                db, student.id, target_track=target_track, company_id=company_id)
        except Exception:
            logger.exception("OA explanation failed for student %s", student.id)
            prediction["explanation"] = {
                "available": False, "message": "Explanation unavailable for this prediction.",
                "positive_contributors": [], "negative_contributors": [],
            }
        prediction["counterfactuals"] = generate_counterfactuals(
            db, student.id, target_track=target_track, company_id=company_id).get("recommendations", [])
    return prediction


def build_student_intelligence(db, student, include_model=True, *,
                               eligibility=None, policy_recommendations=None):
    """Build one evidence snapshot and reuse the established readiness formulas."""
    base = {}
    # Load skill evidence
    dev_profile = db.query(StudentDeveloperProfile).filter_by(student_id=student.id).first()
    projects = db.query(StudentProject).filter_by(student_id=student.id).all()
    internships = db.query(StudentInternship).filter_by(student_id=student.id).all()
    assessment = db.query(StudentSkillAssessment).filter_by(
        student_id=student.id).order_by(StudentSkillAssessment.assessed_at.desc().nullslast(),
        StudentSkillAssessment.created_at.desc(), StudentSkillAssessment.id.desc()).first()

    # Build data dicts
    dev_dict = _dev_profile_dict(dev_profile) if dev_profile else None
    project_dicts = [_project_dict(p) for p in projects]
    internship_dicts = [_internship_dict(i) for i in internships]
    assessment_dict = _assessment_dict(assessment) if assessment else None

    # Compute signals
    cc_signal = competitive_coding_score(dev_dict)
    gh_signal = github_evidence_score(dev_dict)
    completion = profile_completion(dev_dict)

    # OA clearance rate from recruitment history
    oa_rate = _oa_clearance_rate(db, student.id)

    # Eligibility percentage
    elig = eligibility or {}
    total = elig.get("total_companies", 0)
    eligible = elig.get("eligible_companies", 0)
    eligibility_pct = (eligible / total * 100) if total > 0 else None

    # Compute readiness
    service = service_track.compute(eligibility_pct, student_dict(student), assessment_dict, oa_rate)
    product = product_track.compute(cc_signal, gh_signal, project_dicts, internship_dicts, assessment_dict, oa_rate)
    tech = technical.compute(cc_signal, gh_signal, project_dicts, internship_dicts, assessment_dict)

    # Build strengths from available data
    strengths = _compute_strengths(cc_signal, gh_signal, project_dicts, internship_dicts, oa_rate)

    # Enhanced recommendations
    recs = policy_recommendations or []
    recs = _enhance_recommendations(recs, dev_dict, cc_signal, project_dicts, internship_dicts, assessment_dict, elig)

    # 6-Axis Radar Skill Vector for Spider Web Chart (missing data != 0)
    cs_val = technical._score_cs_fundamentals(assessment_dict)
    proj_val = technical._score_projects(project_dicts)
    cc_val = cc_signal.get("score") if cc_signal and cc_signal.get("score") is not None else None
    gh_val = gh_signal.get("score") if gh_signal and gh_signal.get("score") is not None else None
    oa_val = round(oa_rate * 100, 1) if oa_rate is not None else None
    acad_val = min(100.0, round((student.cgpa or 0.0) * 10, 1)) if student.cgpa is not None else None

    base["radar_skills"] = [
        {
            "axis": "DSA / Competitive Coding",
            "score": round(cc_val, 1) if cc_val is not None else None,
            "available": cc_val is not None,
            "label": f"{round(cc_val, 1)}/100" if cc_val is not None else "Not assessed",
            "fullMark": 100,
            "source": "LeetCode / Codeforces / CodeChef",
        },
        {
            "axis": "CS Fundamentals",
            "score": round(cs_val, 1) if cs_val is not None else None,
            "available": cs_val is not None,
            "label": f"{round(cs_val, 1)}/100" if cs_val is not None else "Not assessed",
            "fullMark": 100,
            "source": "Institutional skill assessments (DSA, DBMS, OS, Networks, OOP)",
        },
        {
            "axis": "Project Depth",
            "score": round(proj_val, 1) if proj_val is not None else None,
            "available": proj_val is not None,
            "label": f"{round(proj_val, 1)}/100" if proj_val is not None else "No projects added",
            "fullMark": 100,
            "source": "Full-stack apps, architecture & deployments",
        },
        {
            "axis": "Engineering Evidence",
            "score": round(gh_val, 1) if gh_val is not None else None,
            "available": gh_val is not None,
            "label": f"{round(gh_val, 1)}/100" if gh_val is not None else "Not connected",
            "fullMark": 100,
            "source": "GitHub repositories, languages & verified activity",
        },
        {
            "axis": "Assessment Performance",
            "score": round(oa_val, 1) if oa_val is not None else None,
            "available": oa_val is not None,
            "label": f"{round(oa_val, 1)}/100" if oa_val is not None else "No OA records",
            "fullMark": 100,
            "source": "Recruitment OA clearance & mock assessments",
        },
        {
            "axis": "Academic Foundation",
            "score": round(acad_val, 1) if acad_val is not None else None,
            "available": acad_val is not None,
            "label": f"{round(acad_val, 1)}/100" if acad_val is not None else "Not available",
            "fullMark": 100,
            "source": "CGPA & institutional academic benchmarks",
        },
    ]

    base["tracks"] = {"service": service, "product": product}
    base["technical_readiness"] = tech
    base["competitive_coding"] = cc_signal
    base["github_evidence"] = gh_signal
    base["profile_completion"] = completion
    base["strengths"] = strengths
    base["recommendations"] = recs

    base["oa_readiness"] = build_oa_intelligence(db, student) if include_model else {
        "status": "UNAVAILABLE", "probability": None, "score": None,
        "message": "OA model inference was not requested for this response.",
    }
    base["developer_profile"] = dev_dict
    base["projects"] = project_dicts
    base["internships"] = internship_dicts
    base["skill_assessment"] = assessment_dict
    base["oa_clearance_rate"] = oa_rate
    base["evidence_coverage"] = {
        "service": service["evidence_coverage"], "product": product["evidence_coverage"],
        "technical": tech["evidence_coverage"],
    }
    return base


def _dev_profile_dict(profile):
    return {
        "id": str(profile.id),
        "student_id": str(profile.student_id),
        "leetcode_username": profile.leetcode_username,
        "leetcode_total_solved": profile.leetcode_total_solved,
        "leetcode_easy": profile.leetcode_easy,
        "leetcode_medium": profile.leetcode_medium,
        "leetcode_hard": profile.leetcode_hard,
        "leetcode_contest_rating": profile.leetcode_contest_rating,
        "leetcode_contests": profile.leetcode_contests,
        "codeforces_handle": profile.codeforces_handle,
        "codeforces_rating": profile.codeforces_rating,
        "codeforces_max_rating": profile.codeforces_max_rating,
        "codeforces_rank": profile.codeforces_rank,
        "codeforces_max_rank": profile.codeforces_max_rank,
        "codeforces_contests": profile.codeforces_contests,
        "codeforces_solved_count": profile.codeforces_solved_count,
        "codeforces_recent_unique_solved": profile.codeforces_solved_count,
        "codechef_username": profile.codechef_username,
        "codechef_rating": profile.codechef_rating,
        "codechef_highest_rating": profile.codechef_highest_rating,
        "codechef_stars": profile.codechef_stars,
        "codechef_contests": profile.codechef_contests,
        "github_username": profile.github_username,
        "github_public_repos": profile.github_public_repos,
        "github_followers": profile.github_followers,
        "github_contributions_signal": profile.github_contributions_signal,
        "portfolio_url": profile.portfolio_url,
        "sync_status": profile.sync_status or {},
        "raw_snapshot": profile.raw_snapshot or {},
        "last_synced_at": str(profile.last_synced_at) if profile.last_synced_at else None,
    }



def _project_dict(project):
    status = getattr(project, "verification_status", None)
    if not status:
        status = "TPC_VERIFIED" if project.verified else "UNVERIFIED"
    return {
        "id": str(project.id),
        "student_id": str(project.student_id),
        "title": project.title,
        "description": project.description,
        "github_url": project.github_url,
        "live_url": project.live_url,
        "tech_stack": project.tech_stack or [],
        "project_type": project.project_type,
        "complexity_score": project.complexity_score,
        "verified": project.verified,
        "verification_source": project.verification_source,
        "verification_status": status,
        "verified_by": getattr(project, "verified_by", None),
        "verified_at": str(project.verified_at) if getattr(project, "verified_at", None) else None,
        "verification_note": getattr(project, "verification_note", None),
        "created_at": str(project.created_at) if project.created_at else None,
    }



def _internship_dict(internship):
    return {
        "id": str(internship.id),
        "student_id": str(internship.student_id),
        "company_name": internship.company_name,
        "role": internship.role,
        "start_date": str(internship.start_date) if internship.start_date else None,
        "end_date": str(internship.end_date) if internship.end_date else None,
        "duration_months": internship.duration_months,
        "description": internship.description,
        "tech_stack": internship.tech_stack or [],
        "verification_status": internship.verification_status,
        "verified_by": getattr(internship, "verified_by", None),
        "verified_at": str(internship.verified_at) if getattr(internship, "verified_at", None) else None,
        "verification_note": getattr(internship, "verification_note", None),
        "created_at": str(internship.created_at) if internship.created_at else None,
    }



def _assessment_dict(assessment):
    return {
        "id": str(assessment.id),
        "student_id": str(assessment.student_id),
        "dsa_score": assessment.dsa_score,
        "dbms_score": assessment.dbms_score,
        "os_score": assessment.os_score,
        "cn_score": assessment.cn_score,
        "oop_score": assessment.oop_score,
        "system_design_score": assessment.system_design_score,
        "aptitude_score": assessment.aptitude_score,
        "reasoning_score": assessment.reasoning_score,
        "assessment_source": assessment.assessment_source,
        "assessed_at": str(assessment.assessed_at) if assessment.assessed_at else None,
    }



def _oa_clearance_rate(db, student_id):
    """Calculate OA clearance rate from recruitment history. ABSENT != FAILURE."""
    results = db.query(RecruitmentRoundResult).filter_by(
        student_id=student_id
    ).filter(
        RecruitmentRoundResult.round_name == "OA",
        RecruitmentRoundResult.appeared == True,
    ).all()
    if not results:
        return None
    cleared = sum(1 for r in results if r.status == "CLEARED")
    return cleared / len(results) if results else None



def _compute_strengths(cc_signal, gh_signal, projects, internships, oa_rate):
    """Build strengths list based on actual data. Only show strengths supported by data."""
    strengths = []
    if cc_signal and cc_signal.get("score") is not None and cc_signal["score"] >= 60:
        strengths.append({"label": "Strong coding profile", "source": "competitive_coding", "score": cc_signal["score"]})
    if gh_signal and gh_signal.get("score") is not None and gh_signal["score"] >= 50:
        strengths.append({"label": "Active engineering practice", "source": "github", "score": gh_signal["score"]})
    if projects and len(projects) >= 2:
        deployed = sum(1 for p in projects if p.get("live_url"))
        if deployed >= 1:
            strengths.append({"label": "Multiple deployed projects", "source": "projects"})
        else:
            strengths.append({"label": "Multiple project submissions", "source": "projects"})
    if internships and len(internships) >= 1:
        strengths.append({"label": "Internship experience", "source": "internships"})
    if oa_rate is not None and oa_rate >= 0.5:
        strengths.append({"label": "Good OA clearance history", "source": "recruitment_history"})
    if not strengths:
        strengths.append({"label": "Technical evidence has not yet been assessed", "source": None})
    return strengths



def _enhance_recommendations(recs, dev_profile, cc_signal, projects, internships, assessment, eligibility):
    """Add readiness-driven action recommendations."""
    enhanced = list(recs)

    if not dev_profile:
        enhanced.append({
            "factor": "platform_connection",
            "priority": "HIGH",
            "message": "Connect your coding platform profiles (LeetCode, Codeforces, CodeChef, GitHub) to build technical evidence.",
        })
    else:
        if not dev_profile.get("leetcode_username") and not dev_profile.get("codeforces_handle"):
            enhanced.append({
                "factor": "coding_platforms",
                "priority": "MEDIUM",
                "message": "Connect at least one competitive coding platform to establish DSA evidence.",
            })
        if not dev_profile.get("github_username"):
            enhanced.append({
                "factor": "github_connection",
                "priority": "MEDIUM",
                "message": "Connect your GitHub profile to showcase engineering practice and project evidence.",
            })

    if not projects or len(projects) < 2:
        enhanced.append({
            "factor": "project_evidence",
            "priority": "HIGH",
            "message": "Add at least 2 projects with GitHub links and deployed URLs to strengthen your technical portfolio.",
        })

    if not internships:
        enhanced.append({
            "factor": "internship_experience",
            "priority": "MEDIUM",
            "message": "Add internship experience to strengthen your practical engineering evidence.",
        })

    if not assessment:
        enhanced.append({
            "factor": "cs_fundamentals",
            "priority": "MEDIUM",
            "message": "Complete a CS fundamentals assessment to fill gaps in DBMS, OS, CN, and system design.",
        })

    # Target companies without board cutoffs if eligibility is restricted
    blocked = eligibility.get("blocked_companies", 0)
    total = eligibility.get("total_companies", 0)
    if total > 0 and blocked / total > 0.5:
        # Check if we already have a company_targeting recommendation
        if not any(r.get("factor") == "company_targeting" for r in enhanced):
            enhanced.append({
                "factor": "company_targeting",
                "priority": "HIGH",
                "message": "Focus on companies without board-percentage restrictions, including startup, off-campus, and internship-to-PPO pathways.",
            })

    return enhanced

