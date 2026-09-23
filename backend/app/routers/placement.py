import csv
import io
import json
from collections import Counter
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Query
from fastapi.responses import Response
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from app.auth import get_current_user, require_role
from app.db import get_db
from app.models.tables import Student, AuditLog, Intervention
from app.models.placement import Company, CompanyCriteria, CompanyVisit, RecruitmentRoundResult, ImportRun, Profile
from app.schemas.placement import CriteriaInput, ActionInput, ProfileUpdate
from app.services.ingestion import parse_file, ingest, criteria_dict, company_key
from app.services.diagnosis import student_dict, company_catalog, diagnosis, UNAVAILABLE
from app.services.eligibility import evaluate, lockout

router = APIRouter(prefix="/api", tags=["PlaceIQ"])
staff = require_role("ADMIN", "TPC_COORDINATOR", "MENTOR")
admin = require_role("ADMIN")


def audit(db, user, action, entity, entity_id=None):
    db.add(AuditLog(user_id=user["id"], action=action, entity_type=entity, entity_id=str(entity_id) if entity_id else None))


def owned_student(db, student_id, user):
    if user["role"] == "STUDENT" and user.get("student_id") != str(student_id):
        raise HTTPException(403, "You can only access your own diagnosis")
    student = db.get(Student, student_id)
    if student is None:
        raise HTTPException(404, "Student not found")
    return student


@router.get("/me")
def me(user=Depends(get_current_user)):
    return user


@router.get("/students")
def students(db: Session = Depends(get_db), user=Depends(get_current_user)):
    query = db.query(Student)
    if user["role"] == "STUDENT":
        if not user.get("student_id"):
            return []
        query = query.filter(Student.id == UUID(user["student_id"]))
    return [student_dict(s) for s in query.order_by(Student.name).all()]


@router.get("/students/{student_id}")
def student(student_id: UUID, db: Session = Depends(get_db), user=Depends(get_current_user)):
    return student_dict(owned_student(db, student_id, user))


@router.get("/students/{student_id}/diagnosis")
def student_diagnosis(student_id: UUID, db: Session = Depends(get_db), user=Depends(get_current_user)):
    return diagnosis(db, owned_student(db, student_id, user))


@router.get("/students/{student_id}/{section}")
def student_section(student_id: UUID, section: str, db: Session = Depends(get_db), user=Depends(get_current_user)):
    mapping = {"eligibility": "companies", "companies": "companies", "lockout": "eligibility", "funnel": "funnel",
               "readiness": "tracks", "recommendations": "recommendations", "explanations": "explanations"}
    if section not in mapping:
        raise HTTPException(404, "Unknown diagnosis section")
    return diagnosis(db, owned_student(db, student_id, user))[mapping[section]]


@router.get("/companies")
def companies(db: Session = Depends(get_db), user=Depends(get_current_user)):
    return company_catalog(db)


def save_company(data, db, user, company=None):
    if company is None:
        company = Company()
        db.add(company)
    for key in ("company_name", "role_name", "company_track"):
        setattr(company, key, getattr(data, key))
    company.normalized_key = company_key(data.company_name, data.role_name)
    try:
        db.flush()
        criteria = db.query(CompanyCriteria).filter_by(company_id=company.id).first()
        if criteria is None:
            criteria = CompanyCriteria(company_id=company.id)
            db.add(criteria)
        for key, value in data.model_dump(exclude={"company_name", "role_name", "company_track"}).items():
            setattr(criteria, key, value)
        audit(db, user, "save_company", "company", company.id)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Company and role already exist, or criteria violate constraints")
    return {"id": str(company.id)}


@router.post("/companies", status_code=201)
def create_company(data: CriteriaInput, db: Session = Depends(get_db), user=Depends(admin)):
    return save_company(data, db, user)


@router.put("/companies/{company_id}")
def update_company(company_id: UUID, data: CriteriaInput, db: Session = Depends(get_db), user=Depends(admin)):
    company = db.get(Company, company_id)
    if company is None:
        raise HTTPException(404, "Company not found")
    return save_company(data, db, user, company)


@router.get("/company-visits")
def visits(db: Session = Depends(get_db), user=Depends(staff)):
    return [{"id": str(v.id), "company_id": str(v.company_id), "visit_date": v.visit_date,
             "academic_year": v.academic_year, "criteria_snapshot": v.criteria_snapshot} for v in db.query(CompanyVisit).all()]


@router.post("/uploads/{kind}")
async def upload(kind: str, file: UploadFile = File(...), mode: str = Query("validate", pattern="^(validate|import)$"),
                 sheet: str | None = None, db: Session = Depends(get_db), user=Depends(staff)):
    if kind == "company-criteria" and user["role"] != "ADMIN":
        raise HTTPException(403, "Company criteria imports require ADMIN")
    contents = await file.read(10 * 1024 * 1024 + 1)
    if len(contents) > 10 * 1024 * 1024:
        raise HTTPException(413, "File exceeds 10 MB limit")
    try:
        rows, warnings = parse_file(contents, file.filename or "", kind, sheet)
    except (ValueError, ImportError) as exc:
        raise HTTPException(422, str(exc))
    except Exception:
        raise HTTPException(422, "Could not read this file. Check that it is a valid CSV or Excel workbook.")
    try:
        report = ingest(db, kind, rows, warnings)
        report["mode"] = mode
        if mode == "validate":
            db.rollback()
        else:
            run = ImportRun(user_id=user["id"], data_type=kind, report=report)
            db.add(run)
            db.flush()
            report = {**report, "import_id": str(run.id)}
            run.report = report
            audit(db, user, "import", kind, run.id)
            db.commit()
        return report
    except (ValueError, ImportError) as exc:
        db.rollback()
        raise HTTPException(422, str(exc))
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Import conflicted with existing data; no rows were saved. Revalidate and retry.")


@router.get("/imports")
def imports(db: Session = Depends(get_db), user=Depends(staff)):
    return [{"id": str(r.id), "data_type": r.data_type, "created_at": r.created_at, "report": r.report}
            for r in db.query(ImportRun).order_by(ImportRun.created_at.desc()).limit(100).all()]


@router.get("/imports/{run_id}")
def import_report(run_id: UUID, download: bool = False, db: Session = Depends(get_db), user=Depends(staff)):
    run = db.get(ImportRun, run_id)
    if run is None:
        raise HTTPException(404, "Import not found")
    if not download:
        return run.report
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["row", "field", "error"])
    for issue in run.report["errors"]:
        for error in issue["errors"]:
            writer.writerow([issue["row"], error["field"], error["message"]])
    return Response(output.getvalue(), media_type="text/csv", headers={"Content-Disposition": 'attachment; filename="import-errors.csv"'})


@router.get("/tpc/dashboard")
def dashboard(batch: int | None = None, db: Session = Depends(get_db), user=Depends(staff)):
    query = db.query(Student)
    if batch is not None:
        query = query.filter(Student.batch == batch)
    cohort = query.all()
    catalog = company_catalog(db)
    roster, reasons = [], Counter()
    for student in cohort:
        profile = student_dict(student)
        summary = lockout([evaluate(profile, c["criteria"]) for c in catalog])
        reasons.update(summary["reason_distribution"])
        roster.append({**profile, **summary})
    ids = [s.id for s in cohort]
    rounds = db.query(RecruitmentRoundResult).filter(RecruitmentRoundResult.student_id.in_(ids)).all() if ids else []
    stages = {}
    for result in rounds:
        key = (result.round_order, result.round_name)
        stages.setdefault(key, {"appeared": set(), "cleared": set(), "absent": set(), "not_cleared": set()})
        if result.appeared:
            stages[key]["appeared"].add(result.student_id)
        for status, name in (("CLEARED", "cleared"), ("ABSENT", "absent"), ("NOT_CLEARED", "not_cleared")):
            if result.status == status:
                stages[key][name].add(result.student_id)
    return {"total_students": len(roster), "eligible_students": sum(s["eligible_companies"] > 0 for s in roster),
            "eligibility_locked": sum(s["blocked_companies"] > 0 for s in roster),
            "unknown_students": sum(s["unknown_companies"] > 0 for s in roster),
            "students": roster, "bottlenecks": dict(reasons),
            "funnel": [{"round_name": name, "round_order": order, **{k: len(v) for k, v in counts.items()}} for (order, name), counts in sorted(stages.items())],
            "funnel_note": "Unique students per recorded round across visits; stages may cover different populations. Absence is not failure.",
            "readiness": UNAVAILABLE}


@router.get("/actions")
def actions(db: Session = Depends(get_db), user=Depends(get_current_user)):
    query = db.query(Intervention)
    if user["role"] == "STUDENT":
        if not user.get("student_id"):
            return []
        query = query.filter(Intervention.student_id == UUID(user["student_id"]))
    return [{"id": str(a.id), "student_id": str(a.student_id), "type": a.type, "description": a.description,
             "scheduled_date": a.scheduled_date, "status": a.status} for a in query.order_by(Intervention.created_at.desc()).all()]


@router.post("/actions", status_code=201)
def create_actions(data: ActionInput, db: Session = Depends(get_db), user=Depends(staff)):
    try:
        ids = {UUID(value) for value in data.student_ids}
    except ValueError:
        raise HTTPException(422, "Invalid student ID")
    if db.query(Student).filter(Student.id.in_(ids)).count() != len(ids):
        raise HTTPException(422, "One or more students do not exist")
    for student_id in ids:
        db.add(Intervention(student_id=student_id, teacher_id=user["id"], type=data.type,
                           description=data.description, scheduled_date=data.scheduled_date, status="planned"))
    audit(db, user, "create_actions", "intervention")
    db.commit()
    return {"created": len(ids)}


@router.get("/admin/profiles")
def profiles(db: Session = Depends(get_db), user=Depends(admin)):
    return [{"id": str(p.id), "email": p.email, "role": p.role, "student_id": str(p.student_id) if p.student_id else None} for p in db.query(Profile).all()]


@router.get("/admin/audit")
def audit_logs(db: Session = Depends(get_db), user=Depends(admin)):
    return [{"id": str(a.id), "action": a.action, "entity": a.entity_type, "created_at": a.created_at}
            for a in db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(100).all()]


@router.put("/admin/profiles/{profile_id}")
def update_profile(profile_id: UUID, data: ProfileUpdate, db: Session = Depends(get_db), user=Depends(admin)):
    profile = db.get(Profile, profile_id)
    if profile is None:
        raise HTTPException(404, "Profile not found; provision new accounts using the operator command")
    if str(profile_id) == user["id"] and data.role != "ADMIN":
        raise HTTPException(422, "Ask another administrator to change your own role")
    student_id = None
    if data.role == "STUDENT":
        try:
            student_id = UUID(data.student_id or "")
        except ValueError:
            raise HTTPException(422, "STUDENT requires a valid student ID")
        if db.get(Student, student_id) is None:
            raise HTTPException(422, "Student not found")
    profile.role, profile.student_id = data.role, student_id
    audit(db, user, "update_role", "profile", profile.id)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Student already linked to another profile")
    return {"id": str(profile.id), "role": profile.role, "student_id": str(student_id) if student_id else None}
