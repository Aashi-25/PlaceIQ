"""Generate a BPIT-formatted Placement Readiness Dossier (.docx) using DocxBuilder."""
from __future__ import annotations

from datetime import datetime, timezone
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.models.tables import Student, Intervention
from app.models.placement import StudentProject, StudentInternship
from app.services.diagnosis import diagnosis
from app.services.reports.docx_builder_lib import DocxBuilder

DOCX_MIME = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


def build_dossier_docx(db: Session, student: Student) -> bytes:
    """Build an in-memory BPIT-formatted DOCX readiness dossier for a student."""
    diag = diagnosis(db, student)
    elig = diag.get("eligibility", {})
    oa = diag.get("oa_readiness", {})
    tracks = diag.get("tracks", {})
    tech = diag.get("technical_readiness", {})
    companies = diag.get("companies", [])
    recs = diag.get("recommendations", [])

    projects = db.query(StudentProject).filter_by(student_id=student.id).all()
    internships = db.query(StudentInternship).filter_by(student_id=student.id).all()
    actions = db.query(Intervention).filter_by(student_id=student.id).all()

    doc = DocxBuilder()

    # Section 1: Cover Page
    doc.add_chapter_title("BHAGWAN PARSHURAM INSTITUTE OF TECHNOLOGY")
    doc.add_prelim_title("PlaceIQ — Placement Readiness & Eligibility Dossier")
    doc.add_p(
        f"Candidate: {student.name} | Branch: {student.branch or 'N/A'} | Batch: {student.batch or 'N/A'}",
        jc="center",
        sz=24,
        b=True,
    )
    doc.add_p(
        f"Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}",
        jc="center",
        sz=20,
        i=True,
    )
    doc.add_section_break("cover")

    # Section 2: Preliminary Academic & Eligibility Snapshot
    doc.add_prelim_title("STUDENT PROFILE & ELIGIBILITY OVERVIEW")
    doc.add_table(
        ["Attribute", "Value", "Policy Metric", "Value"],
        [
            ["Full Name", student.name, "Eligible Drives", f"{elig.get('eligible_companies', 0)} / {elig.get('total_companies', 0)}"],
            ["Branch / Batch", f"{student.branch or 'N/A'} / {student.batch or 'N/A'}", "Blocked Drives", str(elig.get("blocked_companies", 0))],
            ["CGPA", str(student.cgpa if student.cgpa is not None else "N/A"), "Lockout Index", f"{elig.get('lockout_index')}%" if elig.get("lockout_index") is not None else "N/A"],
            ["10th / 12th %", f"{student.marks_10 if student.marks_10 is not None else 'N/A'}% / {student.marks_12 if student.marks_12 is not None else 'N/A'}%", "Active Backlogs", str(student.active_backlogs if student.active_backlogs is not None else "N/A")],
        ],
    )
    doc.add_section_break("prelim")

    # Section 3: Stage-Gated Readiness & Evidence
    doc.add_chapter_title("1. STAGE-GATED READINESS DIAGNOSTICS")
    doc.add_body_p(
        "PlaceIQ keeps institutional eligibility, heuristic readiness indicators, and Gate 2 OA probability estimates distinct. "
        "Policy lockouts do not measure engineering capability."
    )
    doc.add_table(
        ["Dimension", "Score / Odds", "Status", "Coverage / Notes"],
        [
            [
                "Gate 2 OA Readiness",
                f"{oa.get('score')}%" if oa.get("score") is not None else "Unavailable",
                oa.get("status", "UNAVAILABLE"),
                f"{oa.get('model_name') or 'N/A'} ({oa.get('confidence') or 'N/A'})",
            ],
            [
                "Technical Readiness",
                f"{tech.get('score')}/100" if tech.get("score") is not None else "Unavailable",
                tech.get("status", "UNAVAILABLE"),
                f"{tech.get('evidence_coverage', 0)}% evidence",
            ],
            [
                "Service Track",
                f"{tracks.get('service', {}).get('score')}/100" if tracks.get("service", {}).get("score") is not None else "Unavailable",
                tracks.get("service", {}).get("status", "UNAVAILABLE"),
                f"{tracks.get('service', {}).get('evidence_coverage', 0)}% evidence",
            ],
            [
                "Product Track",
                f"{tracks.get('product', {}).get('score')}/100" if tracks.get("product", {}).get("score") is not None else "Unavailable",
                tracks.get("product", {}).get("status", "UNAVAILABLE"),
                f"{tracks.get('product', {}).get('evidence_coverage', 0)}% evidence",
            ],
        ],
    )

    doc.add_main_heading("2. Company Eligibility Breakdown")
    if companies:
        doc.add_table(
            ["Company", "Role", "Track", "Status", "Policy Notes"],
            [
                [
                    c.get("company_name", ""),
                    c.get("role_name", ""),
                    c.get("company_track", ""),
                    c.get("status", "UNKNOWN"),
                    ", ".join(r.get("factor", "") for r in c.get("reasons", [])) or "Meets configured cutoffs",
                ]
                for c in companies[:25]
            ],
        )
    else:
        doc.add_body_p("No visiting company criteria configured yet.")

    doc.add_main_heading("3. Verified Engineering Evidence")
    if projects:
        doc.add_table(
            ["Project Title", "Type", "Verification", "Complexity"],
            [
                [
                    p.title,
                    p.project_type or "PROJECT",
                    p.verification_status or ("TPC_VERIFIED" if p.verified else "UNVERIFIED"),
                    str(round(p.complexity_score)) if p.complexity_score is not None else "N/A",
                ]
                for p in projects
            ],
        )
    else:
        doc.add_body_p("No project submissions recorded.")

    if internships:
        doc.add_sub_heading("Internships")
        for i in internships:
            doc.add_bullet(
                f"{i.company_name} ({i.role}):",
                f"{i.duration_months or 'N/A'} months — {i.verification_status or 'UNVERIFIED'}",
            )

    doc.add_main_heading("4. Recommended Next Actions")
    if recs or actions:
        for r in recs:
            doc.add_bullet(f"[{r.get('priority', 'MEDIUM')}]", r.get("message", ""))
        for a in actions:
            doc.add_bullet(f"[TPC {a.type}]", a.description)
    else:
        doc.add_body_p("No specific policy or evidence action items flagged.")

    return doc.save_to_bytes()


def docx_attachment_response(db: Session, student: Student) -> Response:
    """Return a FastAPI attachment Response containing the student's DOCX dossier."""
    docx_bytes = build_dossier_docx(db, student)
    safe_name = "".join(
        c for c in (student.name or "student") if c.isalnum() or c in (" ", "_")
    ).strip().replace(" ", "_") or "student"
    filename = f"PlaceIQ_Dossier_{safe_name}.docx"
    return Response(
        content=docx_bytes,
        media_type=DOCX_MIME,
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Access-Control-Expose-Headers": "Content-Disposition",
        },
    )
