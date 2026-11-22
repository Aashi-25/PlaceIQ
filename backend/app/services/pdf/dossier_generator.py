"""
dossier_generator.py — Generates a professional Placement Readiness Dossier PDF.

Includes:
- Academic & demographic identity
- Opportunity Lockout & visiting company eligibility breakdown
- Multi-track heuristic scores (Service, Product, Technical tracks)
- ML Online Assessment (OA) probability & SHAP feature attributions
- Authenticated engineering evidence (projects, internships, platforms)
- TPC action items & recommendations
"""
from __future__ import annotations

import io
import logging
from datetime import datetime, timezone
from typing import Any

from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, KeepTogether, HRFlowable,
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from sqlalchemy.orm import Session

from app.models.tables import Student, Intervention
from app.models.placement import (
    StudentDeveloperProfile,
    StudentProject,
    StudentInternship,
    StudentSkillAssessment,
    RecruitmentRoundResult,
)
from app.services.diagnosis import diagnosis, student_dict
from app.services.platforms.normalization import (
    competitive_coding_score,
    github_evidence_score,
)
from app.services.readiness import service_track, product_track, technical
from app.ml.predict import predict_oa_readiness
from app.services.explainability.shap_service import explain_oa_prediction

logger = logging.getLogger(__name__)


def _dev_dict(p: StudentDeveloperProfile | None) -> dict | None:
    if not p:
        return None
    return {
        "leetcode_total_solved": p.leetcode_total_solved,
        "leetcode_easy": p.leetcode_easy,
        "leetcode_medium": p.leetcode_medium,
        "leetcode_hard": p.leetcode_hard,
        "codeforces_rating": p.codeforces_rating,
        "codeforces_solved_count": p.codeforces_solved_count,
        "codechef_rating": p.codechef_rating,
        "github_public_repos": p.github_public_repos,
        "github_followers": p.github_followers,
        "github_contributions_signal": p.github_contributions_signal,
    }


def _proj_dict(p: StudentProject) -> dict:
    return {
        "id": str(p.id),
        "title": p.title,
        "project_type": p.project_type,
        "tech_stack": p.tech_stack or [],
        "verified": p.verified,
        "verification_status": p.verification_status or ("TPC_VERIFIED" if p.verified else "UNVERIFIED"),
        "complexity_score": p.complexity_score,
        "live_url": p.live_url,
        "github_url": p.github_url,
    }


def _intern_dict(i: StudentInternship) -> dict:
    return {
        "company_name": i.company_name,
        "role": i.role,
        "duration_months": i.duration_months,
        "verification_status": i.verification_status or "UNVERIFIED",
    }


def _assess_dict(a: StudentSkillAssessment | None) -> dict | None:
    if not a:
        return None
    return {
        "dsa_score": a.dsa_score,
        "dbms_score": a.dbms_score,
        "os_score": a.os_score,
        "cn_score": a.cn_score,
        "oop_score": a.oop_score,
        "aptitude_score": a.aptitude_score,
        "reasoning_score": a.reasoning_score,
    }


def _calc_oa_rate(db: Session, student_id) -> float | None:
    results = db.query(RecruitmentRoundResult).filter_by(
        student_id=student_id
    ).filter(
        RecruitmentRoundResult.round_name == "OA",
        RecruitmentRoundResult.appeared == True,
    ).all()
    if not results:
        return None
    cleared = sum(1 for r in results if r.status == "CLEARED")
    return cleared / len(results)

# ── Color Palette ─────────────────────────────────────────────────────────────
PRIMARY = colors.HexColor("#065f46")       # Emerald 800
SECONDARY = colors.HexColor("#047857")     # Emerald 700
ACCENT_GREEN = colors.HexColor("#059669")  # Emerald 600
DARK_TEXT = colors.HexColor("#1c1917")     # Stone 900
MUTED_TEXT = colors.HexColor("#57534e")    # Stone 600
LIGHT_BG = colors.HexColor("#fafaf9")      # Stone 50
CARD_BG = colors.HexColor("#f5f5f4")       # Stone 100
BORDER_COLOR = colors.HexColor("#e7e5e4")  # Stone 200
RED_TEXT = colors.HexColor("#b91c1c")      # Rose 700
RED_BG = colors.HexColor("#fff1f2")        # Rose 50


def build_dossier_pdf(db: Session, student: Student) -> bytes:
    """Generate and return binary PDF bytes for a student's placement dossier."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        leftMargin=36,
        rightMargin=36,
        topMargin=36,
        bottomMargin=36,
    )

    styles = getSampleStyleSheet()

    # Custom styles
    header_title_style = ParagraphStyle(
        "HeaderTitle",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=18,
        leading=22,
        textColor=PRIMARY,
    )
    header_sub_style = ParagraphStyle(
        "HeaderSub",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9,
        leading=12,
        textColor=MUTED_TEXT,
    )
    section_h2 = ParagraphStyle(
        "SectionH2",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=12,
        leading=15,
        textColor=PRIMARY,
        spaceBefore=10,
        spaceAfter=4,
    )
    cell_bold = ParagraphStyle(
        "CellBold",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=8.5,
        leading=11,
        textColor=DARK_TEXT,
    )
    cell_normal = ParagraphStyle(
        "CellNormal",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8.5,
        leading=11,
        textColor=DARK_TEXT,
    )
    cell_muted = ParagraphStyle(
        "CellMuted",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8,
        leading=10,
        textColor=MUTED_TEXT,
    )
    badge_green = ParagraphStyle(
        "BadgeGreen",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=8,
        leading=10,
        textColor=ACCENT_GREEN,
    )
    badge_red = ParagraphStyle(
        "BadgeRed",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=8,
        leading=10,
        textColor=RED_TEXT,
    )

    # ── Gather Student Data ───────────────────────────────────────────────────
    diag = diagnosis(db, student)
    dev_profile = db.query(StudentDeveloperProfile).filter_by(student_id=student.id).first()
    projects = db.query(StudentProject).filter_by(student_id=student.id).all()
    internships = db.query(StudentInternship).filter_by(student_id=student.id).all()
    assessment = db.query(StudentSkillAssessment).filter_by(
        student_id=student.id
    ).order_by(StudentSkillAssessment.assessed_at.desc()).first()
    actions = db.query(Intervention).filter_by(student_id=student.id).all()

    dev_dict = _dev_dict(dev_profile) if dev_profile else None
    proj_dicts = [_proj_dict(p) for p in projects]
    intern_dicts = [_intern_dict(i) for i in internships]
    assess_dict = _assess_dict(assessment) if assessment else None

    cc_signal = competitive_coding_score(dev_dict)
    gh_signal = github_evidence_score(dev_dict)
    oa_rate = _calc_oa_rate(db, student.id)

    elig = diag.get("eligibility", {})
    total_cos = elig.get("total_companies", 0)
    eligible_cos = elig.get("eligible_companies", 0)
    blocked_cos = elig.get("blocked_companies", 0)
    lockout_idx = elig.get("lockout_index", 0.0)

    # Readiness tracks
    eligibility_pct = (eligible_cos / total_cos * 100) if total_cos > 0 else None
    service_res = service_track.compute(eligibility_pct, student_dict(student), assess_dict, oa_rate)
    product_res = product_track.compute(cc_signal, gh_signal, proj_dicts, intern_dicts, assess_dict, oa_rate)
    tech_res = technical.compute(cc_signal, gh_signal, proj_dicts, intern_dicts, assess_dict)

    # ML OA Prediction & SHAP
    try:
        oa_pred = predict_oa_readiness(db, student.id)
    except Exception as e:
        logger.warning("Could not predict OA: %s", e)
        oa_pred = {"status": "UNAVAILABLE", "probability": None}

    try:
        oa_shap = explain_oa_prediction(db, student.id)
    except Exception as e:
        logger.warning("Could not explain OA: %s", e)
        oa_shap = {"available": False, "positive_contributors": [], "negative_contributors": []}

    story = []

    # ── Header Banner ─────────────────────────────────────────────────────────
    now_str = datetime.now(timezone.utc).strftime("%d %B %Y, %H:%M UTC")
    header_data = [
        [
            Paragraph("BHAGWAN PARSHURAM INSTITUTE OF TECHNOLOGY (BPIT)", header_title_style),
            Paragraph(f"<b>Dossier ID:</b> BPIT-{str(student.id)[:8].upper()}<br/><b>Generated:</b> {now_str}", ParagraphStyle("Right", parent=header_sub_style, alignment=2)),
        ],
        [
            Paragraph("Training & Placement Cell (TnP) · Candidate Readiness & Opportunity Dossier (PlaceIQ)", header_sub_style),
            Paragraph("Confidential — For Campus Recruitment & TnP Evaluation", ParagraphStyle("RightMuted", parent=header_sub_style, alignment=2)),
        ],
    ]
    t_header = Table(header_data, colWidths=[340, 200])
    t_header.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
    ]))
    story.append(t_header)
    story.append(Spacer(1, 6))
    story.append(HRFlowable(width="100%", thickness=1.5, color=PRIMARY, spaceBefore=2, spaceAfter=8))

    # ── Section 1: Candidate Academic Profile ──────────────────────────────────
    story.append(Paragraph("1. Candidate Academic & Institutional Record", section_h2))
    acad_data = [
        [
            Paragraph("Full Name:", cell_bold), Paragraph(student.name or "N/A", cell_normal),
            Paragraph("Enrollment / Roll:", cell_bold), Paragraph(student.enrollment_no or f"PIQ-{str(student.id)[:6]}", cell_normal),
        ],
        [
            Paragraph("Discipline / Branch:", cell_bold), Paragraph(student.branch or "N/A", cell_normal),
            Paragraph("Graduation Batch:", cell_bold), Paragraph(str(student.batch or "N/A"), cell_normal),
        ],
        [
            Paragraph("Current CGPA:", cell_bold), Paragraph(f"<b>{student.cgpa}</b> / 10.0" if student.cgpa else "N/A", cell_normal),
            Paragraph("Active Backlogs:", cell_bold), Paragraph(f"<b>{student.active_backlogs or 0}</b>", cell_normal),
        ],
        [
            Paragraph("10th Standard:", cell_bold), Paragraph(f"{student.marks_10}%" if student.marks_10 else "N/A", cell_normal),
            Paragraph("12th Standard:", cell_bold), Paragraph(f"{student.marks_12}%" if student.marks_12 else "N/A", cell_normal),
        ],
    ]
    t_acad = Table(acad_data, colWidths=[110, 160, 120, 150])
    t_acad.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), LIGHT_BG),
        ("BOX", (0, 0), (-1, -1), 0.5, BORDER_COLOR),
        ("INNERGRID", (0, 0), (-1, -1), 0.5, BORDER_COLOR),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(t_acad)
    story.append(Spacer(1, 8))

    # ── Section 2: Opportunity Lockout & Eligibility ──────────────────────────
    story.append(Paragraph("2. Recruiter Eligibility & Opportunity Lockout Index", section_h2))
    lockout_summary_text = (
        f"<b>Lockout Index:</b> {lockout_idx}% — Candidate is eligible for <b>{eligible_cos}</b> of {total_cos} "
        f"visiting companies ({blocked_cos} blocked due to policy cutoffs)."
    )
    story.append(Paragraph(lockout_summary_text, cell_normal))
    story.append(Spacer(1, 4))

    co_table_rows = [
        [Paragraph("Company", cell_bold), Paragraph("Target Track", cell_bold), Paragraph("Eligibility Status", cell_bold), Paragraph("Criteria / Blocker Reason", cell_bold)]
    ]
    for c in diag.get("companies", [])[:8]:
        is_elig = (c.get("status") == "ELIGIBLE")
        status_para = Paragraph("✅ ELIGIBLE", badge_green) if is_elig else Paragraph(f"❌ {c.get('status')}", badge_red)
        reasons_list = [f"{r['factor']} ({r['actual']} vs {r['operator']} {r['required']})" for r in c.get("reasons", [])]
        reason_text = ", ".join(reasons_list) if reasons_list else "All academic benchmarks met."
        co_table_rows.append([
            Paragraph(c.get("company_name", "Unknown"), cell_bold),
            Paragraph(c.get("company_track", "General"), cell_normal),
            status_para,
            Paragraph(reason_text, cell_muted),
        ])

    t_cos = Table(co_table_rows, colWidths=[130, 90, 110, 210])
    t_cos.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), CARD_BG),
        ("BOX", (0, 0), (-1, -1), 0.5, BORDER_COLOR),
        ("INNERGRID", (0, 0), (-1, -1), 0.5, BORDER_COLOR),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    story.append(t_cos)
    story.append(Spacer(1, 8))

    # ── Section 3: Multi-Track Readiness Indicators ───────────────────────────
    story.append(Paragraph("3. Multi-Track Readiness & Benchmark Indicators", section_h2))

    def _fmt_score(sc_dict):
        if not sc_dict or sc_dict.get("score") is None:
            return "N/A"
        return f"{round(sc_dict.get('score'))} / 100"

    tracks_data = [
        [
            Paragraph("Service Track", cell_bold),
            Paragraph("Product Track", cell_bold),
            Paragraph("Technical Track", cell_bold),
            Paragraph("Evidence Coverage", cell_bold),
        ],
        [
            Paragraph(f"<font size=13 color='#065f46'><b>{_fmt_score(service_res)}</b></font>", cell_normal),
            Paragraph(f"<font size=13 color='#065f46'><b>{_fmt_score(product_res)}</b></font>", cell_normal),
            Paragraph(f"<font size=13 color='#065f46'><b>{_fmt_score(tech_res)}</b></font>", cell_normal),
            Paragraph(f"<font size=13 color='#047857'><b>{round(tech_res.get('evidence_coverage', 0))}%</b></font>", cell_normal),
        ],
        [
            Paragraph("Heuristic: CGPA + Eligibility + Aptitude", cell_muted),
            Paragraph("Heuristic: DSA + Repos + Deployed Apps", cell_muted),
            Paragraph("Heuristic: Core CS + Verified Evidence", cell_muted),
            Paragraph("Authenticity & Verification Weight", cell_muted),
        ],
    ]
    t_tracks = Table(tracks_data, colWidths=[135, 135, 135, 135])
    t_tracks.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), CARD_BG),
        ("BOX", (0, 0), (-1, -1), 0.5, BORDER_COLOR),
        ("INNERGRID", (0, 0), (-1, -1), 0.5, BORDER_COLOR),
        ("ALIGN", (0, 1), (-1, 1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(t_tracks)
    story.append(Spacer(1, 8))

    # ── Section 4: Gate 2 OA ML Prediction & Explainability ───────────────────
    story.append(Paragraph("4. Gate 2 OA ML Clearance Prediction & SHAP Feature Attributions", section_h2))

    prob_val = oa_pred.get("probability")
    prob_str = f"{round(prob_val * 100, 1)}%" if prob_val is not None else "Not Calibrated"
    status_label = oa_pred.get("status", "UNAVAILABLE")

    pos_contrib = oa_shap.get("positive_contributors", []) if oa_shap.get("available") else []
    neg_contrib = oa_shap.get("negative_contributors", []) if oa_shap.get("available") else []
    top_pos = [f"{f['feature']} (+{round(f['impact'], 3)})" for f in pos_contrib][:3]
    top_neg = [f"{f['feature']} ({round(f['impact'], 3)})" for f in neg_contrib][:3]

    ml_rows = [
        [
            Paragraph("Model Prediction:", cell_bold),
            Paragraph(f"<b>{prob_str}</b> clearance probability (Status: <code>{status_label}</code>)", cell_normal),
        ],
        [
            Paragraph("Top Positive Attributions (SHAP):", cell_bold),
            Paragraph(", ".join(top_pos) if top_pos else "Sufficient core baseline features.", cell_normal),
        ],
        [
            Paragraph("Key Risk Factors (SHAP):", cell_bold),
            Paragraph(", ".join(top_neg) if top_neg else "No dominant negative weights detected.", cell_normal),
        ],
    ]
    t_ml = Table(ml_rows, colWidths=[180, 360])
    t_ml.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), LIGHT_BG),
        ("BOX", (0, 0), (-1, -1), 0.5, BORDER_COLOR),
        ("INNERGRID", (0, 0), (-1, -1), 0.5, BORDER_COLOR),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(t_ml)
    story.append(Spacer(1, 8))

    # ── Section 5: Engineering Evidence ───────────────────────────────────────
    story.append(Paragraph("5. Verified Engineering Evidence (Projects & Experience)", section_h2))

    evidence_rows = [
        [Paragraph("Project / Experience", cell_bold), Paragraph("Type", cell_bold), Paragraph("Verification Status", cell_bold), Paragraph("Artifact Notes", cell_bold)]
    ]
    for p in projects[:5]:
        v_status = p.verification_status or ("TPC_VERIFIED" if p.verified else "UNVERIFIED")
        status_para = Paragraph(f"✓ {v_status}", badge_green) if "VERIFIED" in v_status else Paragraph(v_status, cell_muted)
        tech_note = f"Tech: {', '.join(p.tech_stack)}" if p.tech_stack else ""
        p_type = (getattr(p, "project_type", None) or "OTHER").replace("_", " ")
        evidence_rows.append([
            Paragraph(p.title or "Project", cell_bold),
            Paragraph(p_type, cell_normal),
            status_para,
            Paragraph(tech_note or (p.verification_note or "—"), cell_muted),
        ])

    for i in internships[:3]:
        v_status = i.verification_status or "UNVERIFIED"
        status_para = Paragraph(f"✓ {v_status}", badge_green) if v_status == "VERIFIED" else Paragraph(v_status, cell_muted)
        evidence_rows.append([
            Paragraph(f"Internship: {i.company_name}", cell_bold),
            Paragraph(f"{i.role} ({i.duration_months}m)", cell_normal),
            status_para,
            Paragraph(i.description or "—", cell_muted),
        ])

    if len(evidence_rows) == 1:
        evidence_rows.append([Paragraph("No technical projects or internships recorded.", cell_muted), Paragraph("—", cell_muted), Paragraph("—", cell_muted), Paragraph("—", cell_muted)])

    t_ev = Table(evidence_rows, colWidths=[170, 110, 110, 150])
    t_ev.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), CARD_BG),
        ("BOX", (0, 0), (-1, -1), 0.5, BORDER_COLOR),
        ("INNERGRID", (0, 0), (-1, -1), 0.5, BORDER_COLOR),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    story.append(t_ev)
    story.append(Spacer(1, 10))

    # ── Section 6: Assigned Action Plans ──────────────────────────────────────
    if actions:
        story.append(Paragraph("6. TnP Interventions & Prescribed Action Plan", section_h2))
        act_rows = [
            [Paragraph("Focus Area", cell_bold), Paragraph("Assigned Action Item", cell_bold), Paragraph("Status", cell_bold), Paragraph("Target Date", cell_bold)]
        ]
        for a in actions[:4]:
            act_type = getattr(a, "type", None) or getattr(a, "factor", "Skill Prep")
            act_desc = getattr(a, "description", None) or getattr(a, "message", "Improve key benchmark criteria.")
            act_status = getattr(a, "status", "planned")
            act_date = getattr(a, "scheduled_date", None) or getattr(a, "target_date", "Immediate")
            act_rows.append([
                Paragraph(str(act_type).replace("_", " ").title(), cell_bold),
                Paragraph(str(act_desc), cell_normal),
                Paragraph(str(act_status).upper(), badge_green if str(act_status).lower() == "completed" else cell_muted),
                Paragraph(str(act_date), cell_muted),
            ])
        t_act = Table(act_rows, colWidths=[120, 240, 90, 90])
        t_act.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), CARD_BG),
            ("BOX", (0, 0), (-1, -1), 0.5, BORDER_COLOR),
            ("INNERGRID", (0, 0), (-1, -1), 0.5, BORDER_COLOR),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ]))
        story.append(t_act)

    # ── Footer Notice ─────────────────────────────────────────────────────────
    story.append(Spacer(1, 12))
    notice_text = (
        "<i>Notice: PlaceIQ placement predictions and readiness indices are decision-support benchmarks "
        "calibrated against historical recruitment distributions. Verification badges denote authenticated evidence "
        "inspected by TnP coordinators and automated URL/GitHub auditing engines.</i>"
    )
    story.append(Paragraph(notice_text, cell_muted))

    doc.build(story)
    pdf_bytes = buffer.getvalue()
    buffer.close()
    return pdf_bytes
