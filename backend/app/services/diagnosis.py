from app.models.tables import Student
from app.models.placement import Company, CompanyCriteria, RecruitmentRoundResult, CompanyVisit
from app.services.eligibility import evaluate, lockout, recommendations
from app.services.ingestion import criteria_dict, oa_label

UNAVAILABLE = {"status": "UNAVAILABLE", "probability": None,
               "message": "Insufficient historical data for this stage. No calibrated model is available in this milestone."}


def student_dict(student):
    return {"id": str(student.id), **{key: getattr(student, key) for key in
        ("name", "branch", "batch", "cgpa", "marks_10", "marks_12", "active_backlogs")}}


def company_catalog(db):
    criteria = {str(c.company_id): criteria_dict(c) for c in db.query(CompanyCriteria).all()}
    return [{"id": str(c.id), "company_name": c.company_name, "role_name": c.role_name,
             "company_track": c.company_track, "criteria": criteria.get(str(c.id))}
            for c in db.query(Company).order_by(Company.company_name).all()]


def diagnosis(db, student, catalog=None):
    profile = student_dict(student)
    catalog = catalog if catalog is not None else company_catalog(db)
    companies = [{**c, **evaluate(profile, c["criteria"])} for c in catalog]
    summary = lockout(companies)
    results = db.query(RecruitmentRoundResult, Company, CompanyVisit).join(
        Company, Company.id == RecruitmentRoundResult.company_id).join(
        CompanyVisit, CompanyVisit.id == RecruitmentRoundResult.visit_id).filter(
        RecruitmentRoundResult.student_id == student.id).order_by(CompanyVisit.visit_date, RecruitmentRoundResult.round_order).all()
    history = [{"id": str(r.id), "company_name": c.company_name, "role_name": c.role_name,
                "visit_date": str(v.visit_date), "round_name": r.round_name, "round_order": r.round_order,
                "appeared": r.appeared, "status": r.status,
                "oa_label": oa_label(r.appeared, r.status) if r.round_name == "OA" else None} for r, c, v in results]
    return {"student": profile, "eligibility": summary, "companies": companies,
            "funnel": {"history": history, "oa_readiness": UNAVAILABLE, "technical_readiness": UNAVAILABLE},
            "tracks": {"service": UNAVAILABLE, "product": UNAVAILABLE},
            "bottlenecks": summary["reason_distribution"], "explanations": [],
            "explanation_status": "Eligibility reasons are policy comparisons, not SHAP model attributions.",
            "recommendations": recommendations(profile, companies, {c["id"]: c["criteria"] for c in catalog}),
            "message": "Campus opportunity is restricted by eligibility criteria; this does not measure technical capability." if summary["blocked_companies"] else "Eligibility and technical capability are assessed separately."}
