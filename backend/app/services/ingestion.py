"""Shared CSV/Excel ingestion. Validation and import execute the same pipeline."""
import hashlib
import csv
import io
import json
import re
import unicodedata
from datetime import datetime, timezone
import pandas as pd
from pydantic import ValidationError
from app.models.tables import Student
from app.models.placement import (
    Company, CompanyCriteria, CompanyVisit, RecruitmentRoundResult, StudentSkillAssessment,
)
from app.schemas.placement import (
    StudentMaster, CriteriaInput, VisitInput, RoundInput, SkillAssessmentInput,
)

ALIASES = {
    "roll_number": "roll_no", "roll": "roll_no", "enrollment_no": "roll_no", "enrollment_number": "roll_no", "student_id": "roll_no",
    "student_name": "name", "department": "branch", "10th_percentage": "marks_10", "10th": "marks_10",
    "12th_percentage": "marks_12", "12th": "marks_12", "backlogs": "active_backlogs",
    "company": "company_name", "role": "role_name", "track": "company_track", "oa_status": "status",
    "result": "status", "round": "round_name", "order": "round_order", "date": "visit_date",
    "dsa": "dsa_score", "dbms": "dbms_score", "os": "os_score", "cn": "cn_score",
    "computer_networks": "cn_score", "networks": "cn_score", "oop": "oop_score", "oops": "oop_score",
    "system_design": "system_design_score", "aptitude": "aptitude_score", "reasoning": "reasoning_score",
    "source": "assessment_source",
}
SCHEMAS = {
    "students": StudentMaster,
    "company-criteria": CriteriaInput,
    "company-visits": VisitInput,
    "oa-results": RoundInput,
    "recruitment-rounds": RoundInput,
    "skill-assessments": SkillAssessmentInput,
    "mock-assessments": SkillAssessmentInput,
}


def normalize(value):
    return " ".join(unicodedata.normalize("NFKC", str(value)).strip().upper().split())


def hash_roll(value):
    return hashlib.sha256(normalize(value).encode("utf-8")).hexdigest()


def company_key(name, role):
    return normalize(name) + "|" + normalize(role)


def header(value, kind=None):
    key = re.sub(r"[^a-z0-9]+", "_", str(value).strip().lower()).strip("_")
    if kind in {"skill-assessments", "mock-assessments"} and key in {"date", "assessment_date", "test_date"}:
        return "assessed_at"
    return ALIASES.get(key, key)


def normalize_status(value):
    value = normalize(value).replace(" ", "_")
    if value in {"QUALIFIED", "SELECTED", "CLEARED", "YES", "PASS", "PASSED", "1"}:
        return "CLEARED"
    if value in {"NOT_CLEARED", "NOT_QUALIFIED", "NOT_SELECTED", "NO", "FAIL", "FAILED", "0"}:
        return "NOT_CLEARED"
    if value in {"ABSENT", "DID_NOT_APPEAR"}:
        return "ABSENT"
    if value == "PENDING":
        return value
    raise ValueError("Unrecognized recruitment status")


def oa_label(appeared, status):
    return {"CLEARED": 1, "NOT_CLEARED": 0}.get(status) if appeared else None


def parse_file(contents, filename, kind, sheet=None):
    if kind not in SCHEMAS:
        raise ValueError("Unsupported data type")
    if filename.lower().endswith(".csv"):
        # CSV exports often include a short title row before the real header.
        records = list(csv.reader(io.StringIO(contents.decode("utf-8-sig"))))
        frame = pd.DataFrame(records).fillna("")
    elif filename.lower().endswith((".xlsx", ".xls")):
        frame = pd.read_excel(io.BytesIO(contents), sheet_name=sheet or 0, header=None, dtype=str, keep_default_na=False)
    else:
        raise ValueError("Use a CSV, XLSX or XLS file")
    expected = set(SCHEMAS[kind].model_fields)
    scores = [(len({header(v, kind) for v in frame.iloc[i]} & expected), i) for i in range(min(20, len(frame)))]
    if not scores or max(scores)[0] < 2:
        raise ValueError("Could not confidently detect a header in the first 20 rows")
    best = max(score for score, _ in scores)
    index = next(i for score, i in scores if score == best)
    columns = [header(v, kind) for v in frame.iloc[index]]
    relevant = [v for v in columns if v in expected]
    if len(set(relevant)) != len(relevant):
        raise ValueError("Multiple columns map to the same field; rename ambiguous headers")
    warnings = [f"Ignored column: {v}" for v in columns if v and v not in expected]
    rows = []
    for i in range(index + 1, len(frame)):
        values = frame.iloc[i].tolist()
        if not any(str(v).strip() for v in values):
            continue
        rows.append((i + 1, {k: str(v).strip() for k, v in zip(columns, values) if k in expected and str(v).strip()}))
    return rows, warnings


def criteria_dict(criteria):
    return {k: getattr(criteria, k) for k in ("min_cgpa", "min_10th", "min_12th", "max_active_backlogs", "branches", "batches", "additional_criteria")}


def find_company(db, data):
    company = db.query(Company).filter_by(normalized_key=company_key(data.company_name, data.role_name)).first()
    if not company:
        raise ValueError("Unknown company/role; import company criteria first")
    return company


def ingest(db, kind, rows, warnings):
    accepted, issues, seen = 0, [], set()
    for row_number, original in rows:
        data = dict(original)
        raw_status = data.get("status", "")
        try:
            if kind == "company-criteria":
                track = normalize(data.get("company_track", ""))
                data["company_track"] = {"MASS": "SERVICE", "CORE TECH": "PRODUCT"}.get(track, track)
                for key in ("branches", "batches"):
                    data[key] = [v.strip() for v in re.split(r"[,;|]", data.get(key, "")) if v.strip()]
                if "additional_criteria" in data:
                    data["additional_criteria"] = json.loads(data["additional_criteria"])
            if kind in {"oa-results", "recruitment-rounds"}:
                if len(raw_status) > 100:
                    raise ValueError("Status exceeds 100 characters")
                if kind == "oa-results":
                    data.setdefault("round_name", "OA")
                    data.setdefault("round_order", 1)
                    if normalize(data["round_name"]) != "OA" or str(data["round_order"]) != "1":
                        raise ValueError("OA sheets must use round OA, order 1; use recruitment-rounds for other stages")
                data["round_name"] = normalize(data.get("round_name", ""))
                data["status"] = normalize_status(raw_status)
                # Absence is explicit; positive/negative results do not infer participation.
                if data["status"] == "ABSENT":
                    data.setdefault("appeared", False)
            parsed = SCHEMAS[kind].model_validate(data)
            if kind == "students":
                identity = hash_roll(parsed.roll_no)
            elif kind == "company-criteria":
                identity = company_key(parsed.company_name, parsed.role_name)
            elif kind == "company-visits":
                identity = (company_key(parsed.company_name, parsed.role_name), parsed.visit_date)
            elif kind in {"skill-assessments", "mock-assessments"}:
                identity = (hash_roll(parsed.roll_no), parsed.assessment_source, str(parsed.assessed_at))
                score_fields = [
                    parsed.dsa_score, parsed.dbms_score, parsed.os_score, parsed.cn_score,
                    parsed.oop_score, parsed.system_design_score, parsed.aptitude_score, parsed.reasoning_score,
                ]
                if all(s is None for s in score_fields):
                    raise ValueError("At least one score must be provided (0-100)")
            else:
                identity = (hash_roll(parsed.roll_no), company_key(parsed.company_name, parsed.role_name), parsed.visit_date, parsed.round_order)
                if (parsed.status == "ABSENT") == parsed.appeared:
                    raise ValueError("Appeared contradicts status; non-absent outcomes require appeared=true")
            if identity in seen:
                raise ValueError("Duplicate record within this file")
            seen.add(identity)
            if kind == "students":
                obj = db.query(Student).filter_by(hashed_roll_no=identity).first()
                if obj is None:
                    obj = Student(hashed_roll_no=identity)
                    db.add(obj)
                for key, value in parsed.model_dump(exclude={"roll_no"}).items():
                    setattr(obj, key, value)
                obj.department = parsed.branch
            elif kind == "company-criteria":
                company = db.query(Company).filter_by(normalized_key=identity).first()
                if company is None:
                    company = Company(normalized_key=identity)
                    db.add(company)
                for key in ("company_name", "role_name", "company_track"):
                    setattr(company, key, getattr(parsed, key))
                db.flush()
                criteria = db.query(CompanyCriteria).filter_by(company_id=company.id).first()
                if criteria is None:
                    criteria = CompanyCriteria(company_id=company.id)
                    db.add(criteria)
                for key, value in parsed.model_dump(exclude={"company_name", "role_name", "company_track"}).items():
                    setattr(criteria, key, value)
            elif kind == "company-visits":
                company = find_company(db, parsed)
                if db.query(CompanyVisit).filter_by(company_id=company.id, visit_date=parsed.visit_date).first():
                    raise ValueError("Visit already exists")
                criteria = db.query(CompanyCriteria).filter_by(company_id=company.id).first()
                if criteria is None:
                    raise ValueError("Company criteria missing")
                db.add(CompanyVisit(company_id=company.id, visit_date=parsed.visit_date, academic_year=parsed.academic_year, criteria_snapshot=criteria_dict(criteria)))
            elif kind in {"skill-assessments", "mock-assessments"}:
                student = db.query(Student).filter_by(hashed_roll_no=hash_roll(parsed.roll_no)).first()
                if student is None:
                    raise ValueError("Unknown student; import student master first")
                assessed_datetime = (
                    datetime.combine(parsed.assessed_at, datetime.min.time(), tzinfo=timezone.utc)
                    if parsed.assessed_at else datetime.now(timezone.utc)
                )
                assessment = StudentSkillAssessment(
                    student_id=student.id,
                    dsa_score=parsed.dsa_score,
                    dbms_score=parsed.dbms_score,
                    os_score=parsed.os_score,
                    cn_score=parsed.cn_score,
                    oop_score=parsed.oop_score,
                    system_design_score=parsed.system_design_score,
                    aptitude_score=parsed.aptitude_score,
                    reasoning_score=parsed.reasoning_score,
                    assessment_source=parsed.assessment_source,
                    assessed_at=assessed_datetime,
                )
                db.add(assessment)
            else:
                student = db.query(Student).filter_by(hashed_roll_no=hash_roll(parsed.roll_no)).first()
                if student is None:
                    raise ValueError("Unknown student; import student master first")
                company = find_company(db, parsed)
                visit = db.query(CompanyVisit).filter_by(company_id=company.id, visit_date=parsed.visit_date).first()
                if visit is None:
                    raise ValueError("Unknown company visit; import visit data first")
                if db.query(RecruitmentRoundResult).filter_by(student_id=student.id, visit_id=visit.id, round_order=parsed.round_order).first():
                    raise ValueError("Round result already exists; duplicate not imported")
                other = db.query(RecruitmentRoundResult).filter_by(visit_id=visit.id, round_order=parsed.round_order).first()
                if other and other.round_name != parsed.round_name:
                    raise ValueError("Round name conflicts with this visit's round order")
                db.add(RecruitmentRoundResult(student_id=student.id, company_id=company.id, visit_id=visit.id,
                    round_name=parsed.round_name, round_order=parsed.round_order, appeared=parsed.appeared,
                    status=parsed.status, raw_status=raw_status))
            db.flush()
            accepted += 1
        except ValidationError as exc:
            issues.append({"row": row_number, "errors": [{"field": ".".join(str(p) for p in e["loc"]), "message": e["msg"]} for e in exc.errors()]})
        except (ValueError, TypeError) as exc:
            issues.append({"row": row_number, "errors": [{"field": "row", "message": str(exc)}]})
    return {"rows_received": len(rows), "rows_accepted": accepted, "rows_rejected": len(issues),
            "warnings": warnings, "errors": issues}
