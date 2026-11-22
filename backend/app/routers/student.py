"""Student portal — all operations derive ownership from the authenticated JWT.

STUDENT can only: read own record, edit own developer profile, own projects, own internships.
STUDENT cannot: change CGPA, board marks, backlog count, OA outcomes, company rules, view other students.
Enforcement is in the backend via linked_student() and owned_item(). Frontend hiding is NOT relied on.
"""
import asyncio
from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.auth import require_role
from app.db import get_db
from app.models.tables import Student
from app.models.placement import (
    StudentDeveloperProfile, StudentProject, StudentInternship,
    StudentSkillAssessment, RecruitmentRoundResult,
)
from app.schemas.student import (
    DeveloperProfileUpdate, ProjectCreate, ProjectUpdate,
    InternshipCreate, InternshipUpdate,
)
from app.services.diagnosis import diagnosis, student_dict, company_catalog
from app.services.readiness.interview_readiness import compute_interview_readiness
from app.services.eligibility import evaluate, lockout
from app.services.platforms import leetcode, codeforces, codechef, github
from app.services.platforms.url_parser import extract_platform_handle
from app.services.platforms.normalization import (
    competitive_coding_score, github_evidence_score, profile_completion,
)
from app.services.readiness import service_track, product_track, technical
from app.ml.predict import predict_oa_readiness
from app.services.explainability.shap_service import explain_oa_prediction
from app.services.counterfactual.counterfactual_engine import generate_counterfactuals
from app.services.verification.project_verifier import auto_verify_project
from app.services.pdf.dossier_generator import build_dossier_pdf

router = APIRouter(prefix="/api/student", tags=["Student portal"])


# ── Dependencies ──────────────────────────────────────────

def linked_student(db: Session = Depends(get_db), user=Depends(require_role("STUDENT"))):
    """Resolve the authenticated student. Raises 403 if no linked profile."""
    if not user.get("student_id"):
        raise HTTPException(403, "Your account needs a linked student profile. Contact your TPC.")
    student = db.get(Student, UUID(user["student_id"]))
    if student is None:
        raise HTTPException(404, "Linked student profile not found")
    return student


def _student_id(student: Student) -> UUID:
    return student.id


# ── Basic info ────────────────────────────────────────────

@router.get("/me")
def me(student=Depends(linked_student)):
    return student_dict(student)


@router.get("/export-pdf")
def export_pdf(student=Depends(linked_student), db: Session = Depends(get_db)):
    """Generate and download personal Placement Readiness Dossier PDF."""
    pdf_bytes = build_dossier_pdf(db, student)
    safe_name = "".join(c for c in (student.name or "student") if c.isalnum() or c in (" ", "_")).strip().replace(" ", "_")
    filename = f"PlaceIQ_Dossier_{safe_name}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Access-Control-Expose-Headers": "Content-Disposition",
        },
    )


@router.get("/dashboard")
def dashboard_endpoint(student=Depends(linked_student), db: Session = Depends(get_db)):
    """Enhanced student dashboard with readiness data."""
    base = diagnosis(db, student)

    # Load skill evidence
    dev_profile = db.query(StudentDeveloperProfile).filter_by(student_id=student.id).first()
    projects = db.query(StudentProject).filter_by(student_id=student.id).all()
    internships = db.query(StudentInternship).filter_by(student_id=student.id).all()
    assessment = db.query(StudentSkillAssessment).filter_by(
        student_id=student.id).order_by(StudentSkillAssessment.assessed_at.desc()).first()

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
    elig = base.get("eligibility", {})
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
    recs = base.get("recommendations", [])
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

    # Gate 2 Model-based OA Prediction, SHAP, and Constrained Counterfactuals
    oa_pred = predict_oa_readiness(db, student.id, target_track="PRODUCT")
    if oa_pred.get("status") in ("MODEL", "DEMO_MODEL"):
        oa_pred["explanation"] = explain_oa_prediction(db, student.id, target_track="PRODUCT")
        oa_pred["counterfactuals"] = generate_counterfactuals(db, student.id, target_track="PRODUCT").get("recommendations", [])
    base["oa_readiness"] = oa_pred

    return base


@router.get("/oa-readiness")
def oa_readiness(
    company_id: UUID | None = Query(None, description="Optional target company ID for company-specific criteria"),
    target_track: str = Query("PRODUCT", description="Target track context (PRODUCT or SERVICE)"),
    student=Depends(linked_student),
    db: Session = Depends(get_db),
):
    """Return real model-based OA clearance prediction, SHAP explanation, and counterfactuals."""
    pred = predict_oa_readiness(db, student.id, target_track=target_track, company_id=company_id)
    if pred.get("status") in ("MODEL", "DEMO_MODEL"):
        pred["explanation"] = explain_oa_prediction(db, student.id, target_track=target_track, company_id=company_id)
        pred["counterfactuals"] = generate_counterfactuals(db, student.id, target_track=target_track, company_id=company_id).get("recommendations", [])
    return pred


@router.get("/interview-readiness")
def interview_readiness(student=Depends(linked_student), db: Session = Depends(get_db)):
    """
    Gate 3 — Technical Interview Readiness Index.

    Computes a transparent weighted index (not a black-box probability) using
    three layers that the OA readiness model ignores:
      - Layer 1 (40%): Skill Depth — DSA, System Design, OOP, DBMS, OS, CN
      - Layer 2 (35%): Evidence Depth — project complexity, tech breadth, internship
      - Layer 3 (25%): Engineering Activity — GitHub activity, competitive coding

    Returns factor contributions (SHAP-style), gaps, and actionable recommendations.
    """
    assessment = db.query(StudentSkillAssessment).filter_by(
        student_id=student.id
    ).order_by(StudentSkillAssessment.assessed_at.desc()).first()

    projects = db.query(StudentProject).filter_by(student_id=student.id).all()
    internships = db.query(StudentInternship).filter_by(student_id=student.id).all()
    dev_profile_obj = db.query(StudentDeveloperProfile).filter_by(student_id=student.id).first()

    assessment_dict = {
        "dsa_score":           assessment.dsa_score if assessment else None,
        "system_design_score": assessment.system_design_score if assessment else None,
        "oop_score":           assessment.oop_score if assessment else None,
        "dbms_score":          assessment.dbms_score if assessment else None,
        "os_score":            assessment.os_score if assessment else None,
        "cn_score":            assessment.cn_score if assessment else None,
    } if assessment else None

    projects_list = [
        {
            "verification_status": p.verification_status,
            "complexity_score":    p.complexity_score,
            "tech_stack":          p.tech_stack or [],
        }
        for p in projects
    ]

    internships_list = [
        {
            "verification_status": i.verification_status,
            "duration_months":     i.duration_months,
            "tech_stack":          i.tech_stack or [],
        }
        for i in internships
    ]

    dev_dict = _dev_profile_dict(dev_profile_obj) if dev_profile_obj else None

    return compute_interview_readiness(
        skill_assessment=assessment_dict,
        projects=projects_list,
        internships=internships_list,
        dev_profile=dev_dict,
    )


@router.get("/eligibility")
@router.get("/companies")
def eligibility(student=Depends(linked_student), db: Session = Depends(get_db)):
    return diagnosis(db, student)


@router.get("/actions")
def actions(student=Depends(linked_student), db: Session = Depends(get_db)):
    base = diagnosis(db, student)
    dev_profile = db.query(StudentDeveloperProfile).filter_by(student_id=student.id).first()
    projects = db.query(StudentProject).filter_by(student_id=student.id).all()
    internships = db.query(StudentInternship).filter_by(student_id=student.id).all()
    assessment = db.query(StudentSkillAssessment).filter_by(
        student_id=student.id).order_by(StudentSkillAssessment.assessed_at.desc()).first()

    dev_dict = _dev_profile_dict(dev_profile) if dev_profile else None
    cc_signal = competitive_coding_score(dev_dict)
    elig = base.get("eligibility", {})

    recs = base.get("recommendations", [])
    recs = _enhance_recommendations(
        recs, dev_dict, cc_signal,
        [_project_dict(p) for p in projects],
        [_internship_dict(i) for i in internships],
        _assessment_dict(assessment) if assessment else None,
        elig,
    )
    return recs


# ── Developer Profile ─────────────────────────────────────

@router.get("/developer-profile")
def get_developer_profile(student=Depends(linked_student), db: Session = Depends(get_db)):
    profile = db.query(StudentDeveloperProfile).filter_by(student_id=student.id).first()
    if profile is None:
        return {"student_id": str(student.id), "exists": False}
    return {**_dev_profile_dict(profile), "exists": True}


PLATFORM_STATS_MAP = {
    "leetcode_username": ("leetcode", ["leetcode_total_solved", "leetcode_easy", "leetcode_medium", "leetcode_hard", "leetcode_contest_rating", "leetcode_contests"]),
    "codeforces_handle": ("codeforces", ["codeforces_rating", "codeforces_max_rating", "codeforces_rank", "codeforces_max_rank", "codeforces_contests", "codeforces_solved_count"]),
    "codechef_username": ("codechef", ["codechef_rating", "codechef_highest_rating", "codechef_stars", "codechef_contests"]),
    "github_username": ("github", ["github_public_repos", "github_followers", "github_contributions_signal"]),
}


@router.put("/developer-profile")
def update_developer_profile(
    data: DeveloperProfileUpdate,
    student=Depends(linked_student),
    db: Session = Depends(get_db),
):
    """Save/update platform handles. Only handles — stats come from sync."""
    profile = db.query(StudentDeveloperProfile).filter_by(student_id=student.id).first()
    if profile is None:
        profile = StudentDeveloperProfile(student_id=student.id)
        db.add(profile)

    current_sync_status = dict(profile.sync_status or {})

    # Only update handle fields (student cannot set stats directly)
    # Extracts clean username even if student inputs a full URL or handle
    for field, (platform_key, stats_fields) in PLATFORM_STATS_MAP.items():
        value = getattr(data, field)
        if value and value.strip():
            clean = extract_platform_handle(platform_key, value)
            setattr(profile, field, clean)
        else:
            setattr(profile, field, None)
            # Clear stale cached stats for this platform when handle is cleared
            for stat in stats_fields:
                setattr(profile, stat, None)
            current_sync_status.pop(platform_key, None)

    profile.sync_status = current_sync_status

    if data.portfolio_url is not None:
        p_url = data.portfolio_url.strip() if data.portfolio_url else None
        # Never store github profile URLs as the portfolio link
        if p_url and "github.com/" in p_url.lower():
            profile.portfolio_url = None
        else:
            profile.portfolio_url = p_url

    db.commit()
    db.refresh(profile)
    return {**_dev_profile_dict(profile), "exists": True}


# ── Platform Sync ─────────────────────────────────────────

SYNC_COOLDOWN_SECONDS = 300  # 5 minutes


@router.post("/platforms/sync")
async def sync_platforms(
    force: bool = False,
    student=Depends(linked_student),
    db: Session = Depends(get_db),
):
    """Trigger refresh of platform data with 5-minute cooldown protection."""
    profile = db.query(StudentDeveloperProfile).filter_by(student_id=student.id).first()
    if profile is None:
        raise HTTPException(400, "Save your platform handles first before syncing")

    # Enforce 5-minute cooldown unless force=True
    if not force and profile.last_synced_at:
        last_sync = profile.last_synced_at
        if last_sync.tzinfo is None:
            last_sync = last_sync.replace(tzinfo=timezone.utc)
        elapsed = (datetime.now(timezone.utc) - last_sync).total_seconds()
        if elapsed < SYNC_COOLDOWN_SECONDS:
            remaining = int(SYNC_COOLDOWN_SECONDS - elapsed)
            raise HTTPException(
                status_code=429,
                detail=f"Sync cooldown active. Next sync available in {remaining}s (cooldown is 5 minutes).",
                headers={"Retry-After": str(remaining)},
            )

    results = {}

    # Run all fetches concurrently with force_refresh=True for real-time sync
    tasks = {}
    if profile.leetcode_username:
        tasks["leetcode"] = leetcode.fetch_profile(profile.leetcode_username, force_refresh=True)
    if profile.codeforces_handle:
        tasks["codeforces"] = codeforces.fetch_profile(profile.codeforces_handle, force_refresh=True)
    if profile.codechef_username:
        tasks["codechef"] = codechef.fetch_profile(profile.codechef_username, force_refresh=True)
    if profile.github_username:
        tasks["github"] = github.fetch_profile(profile.github_username, force_refresh=True)

    if not tasks:
        return {"message": "No platform handles configured", "results": {}}

    results = {}
    raw_snapshots = {}

    fetched = await asyncio.gather(*tasks.values(), return_exceptions=True)

    for platform, data in zip(tasks.keys(), fetched):
        if isinstance(data, Exception):
            results[platform] = {"status": "ERROR", "message": str(data)}
            continue
        if data is None:
            results[platform] = {"status": "UNAVAILABLE", "message": "Platform API unreachable or rate-limited"}
            continue

        if data.get("status") == "NOT_FOUND":
            results[platform] = {
                "status": "NOT_FOUND",
                "message": data.get("message", "User/handle not found on platform"),
            }
            continue

        # Extract summary details and raw snapshot
        summary = data.get("summary") or {}
        raw_snapshots[platform] = data.get("raw_data") or {}

        # Apply model attributes
        for key, value in data.items():
            if key not in ("summary", "raw_data") and hasattr(profile, key):
                setattr(profile, key, value)

        default_sources = {
            "leetcode": "PUBLIC_GRAPHQL",
            "codeforces": "OFFICIAL_API",
            "codechef": "COMMUNITY_API",
            "github": "OFFICIAL_API",
        }
        source = summary.get("source") or data.get("sync_source") or default_sources.get(platform, "PUBLIC_API")
        ownership = summary.get("ownership_status") or data.get("ownership_status") or "SELF_DECLARED"
        results[platform] = {
            "status": "SUCCESS",
            "source": source,
            "ownership_status": ownership,
            **summary,
        }

    profile.sync_status = results
    profile.raw_snapshot = raw_snapshots
    profile.last_synced_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(profile)

    return {"results": results, "profile": _dev_profile_dict(profile)}


# ── Projects CRUD ─────────────────────────────────────────

@router.get("/projects")
def list_projects(student=Depends(linked_student), db: Session = Depends(get_db)):
    projects = db.query(StudentProject).filter_by(student_id=student.id).order_by(StudentProject.created_at.desc()).all()
    return [_project_dict(p) for p in projects]


@router.post("/projects", status_code=201)
def create_project(data: ProjectCreate, student=Depends(linked_student), db: Session = Depends(get_db)):
    # Limit to 20 projects per student
    count = db.query(StudentProject).filter_by(student_id=student.id).count()
    if count >= 20:
        raise HTTPException(400, "Maximum 20 projects allowed")

    project = StudentProject(
        student_id=student.id,
        title=data.title,
        description=data.description,
        github_url=data.github_url,
        live_url=data.live_url,
        tech_stack=data.tech_stack,
        project_type=data.project_type,
        verified=False,
        verification_source=None,
    )
    db.add(project)
    db.commit()
    db.refresh(project)
    return _project_dict(project)


@router.put("/projects/{project_id}")
def update_project(project_id: UUID, data: ProjectUpdate, student=Depends(linked_student), db: Session = Depends(get_db)):
    project = _owned_project(db, project_id, student)
    for field in ("title", "description", "github_url", "live_url", "tech_stack", "project_type"):
        setattr(project, field, getattr(data, field))
    # Student cannot change verification status
    db.commit()
    db.refresh(project)
    return _project_dict(project)


@router.delete("/projects/{project_id}")
def delete_project(project_id: UUID, student=Depends(linked_student), db: Session = Depends(get_db)):
    project = _owned_project(db, project_id, student)
    db.delete(project)
    db.commit()
    return {"deleted": str(project_id)}


@router.post("/projects/{project_id}/auto-check")
def self_check_project(
    project_id: UUID,
    student=Depends(linked_student),
    db: Session = Depends(get_db),
):
    """Student can self-inspect their live deployment and GitHub link."""
    project = _owned_project(db, project_id, student)
    report = auto_verify_project(project, apply=False, db=db)
    return {
        "report": report,
        "project": _project_dict(project),
    }


def _owned_project(db, project_id, student):
    project = db.get(StudentProject, project_id)
    if project is None or project.student_id != student.id:
        raise HTTPException(404, "Project not found")
    return project


# ── Internships CRUD ──────────────────────────────────────

@router.get("/internships")
def list_internships(student=Depends(linked_student), db: Session = Depends(get_db)):
    internships = db.query(StudentInternship).filter_by(student_id=student.id).order_by(StudentInternship.created_at.desc()).all()
    return [_internship_dict(i) for i in internships]


@router.post("/internships", status_code=201)
def create_internship(data: InternshipCreate, student=Depends(linked_student), db: Session = Depends(get_db)):
    count = db.query(StudentInternship).filter_by(student_id=student.id).count()
    if count >= 10:
        raise HTTPException(400, "Maximum 10 internships allowed")

    internship = StudentInternship(
        student_id=student.id,
        company_name=data.company_name,
        role=data.role,
        start_date=data.start_date,
        end_date=data.end_date,
        duration_months=data.duration_months,
        description=data.description,
        tech_stack=data.tech_stack,
        verification_status="UNVERIFIED",
    )
    db.add(internship)
    db.commit()
    db.refresh(internship)
    return _internship_dict(internship)


@router.put("/internships/{internship_id}")
def update_internship(internship_id: UUID, data: InternshipUpdate, student=Depends(linked_student), db: Session = Depends(get_db)):
    internship = _owned_internship(db, internship_id, student)
    for field in ("company_name", "role", "start_date", "end_date", "duration_months", "description", "tech_stack"):
        setattr(internship, field, getattr(data, field))
    # Student cannot change verification status
    db.commit()
    db.refresh(internship)
    return _internship_dict(internship)


@router.delete("/internships/{internship_id}")
def delete_internship(internship_id: UUID, student=Depends(linked_student), db: Session = Depends(get_db)):
    internship = _owned_internship(db, internship_id, student)
    db.delete(internship)
    db.commit()
    return {"deleted": str(internship_id)}


def _owned_internship(db, internship_id, student):
    internship = db.get(StudentInternship, internship_id)
    if internship is None or internship.student_id != student.id:
        raise HTTPException(404, "Internship not found")
    return internship


# ── Helpers ───────────────────────────────────────────────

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
