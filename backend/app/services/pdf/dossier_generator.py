"""
dossier_generator.py — Generates a visual, data-driven Placement Readiness Dossier PDF.

Includes:
- Academic & institutional identity
- Eligibility & Role Qualification breakdown with vector Pie Chart
- Readiness & Benchmark Indicators with vector Horizontal Bar Chart
- Gate 2 OA ML prediction & SHAP feature attributions with vector Bar Chart
- Synced coding platform metrics (LeetCode / GitHub) + Projects & Internships
- Personalized Action Plan from live diagnostic & interview readiness data
"""
from __future__ import annotations

import io
import logging
from datetime import datetime, timezone

from reportlab.graphics.charts.barcharts import HorizontalBarChart
from reportlab.graphics.charts.piecharts import Pie
from reportlab.graphics.shapes import Drawing, Rect, String
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import (
    HRFlowable,
    KeepTogether,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)
from sqlalchemy.orm import Session

from app.ml.predict import predict_oa_readiness
from app.models.placement import (
    RecruitmentRoundResult,
    StudentDeveloperProfile,
    StudentInternship,
    StudentProject,
    StudentSkillAssessment,
)
from app.models.tables import Intervention, Student
from app.services.diagnosis import diagnosis, student_dict
from app.services.explainability.shap_service import explain_oa_prediction
from app.services.platforms.normalization import (
    competitive_coding_score,
    github_evidence_score,
)
from app.services.readiness import product_track, service_track, technical
from app.services.readiness.interview_readiness import compute_interview_readiness

logger = logging.getLogger(__name__)


def _dev_dict(p: StudentDeveloperProfile | None) -> dict | None:
    if not p:
        return None
    return {
        "leetcode_username": p.leetcode_username,
        "leetcode_total_solved": p.leetcode_total_solved,
        "leetcode_easy": p.leetcode_easy,
        "leetcode_medium": p.leetcode_medium,
        "leetcode_hard": p.leetcode_hard,
        "codeforces_rating": p.codeforces_rating,
        "codeforces_solved_count": p.codeforces_solved_count,
        "codechef_rating": p.codechef_rating,
        "github_username": p.github_username,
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
    results = (
        db.query(RecruitmentRoundResult)
        .filter_by(student_id=student_id)
        .filter(
            RecruitmentRoundResult.round_name == "OA",
            RecruitmentRoundResult.appeared == True,
        )
        .all()
    )
    if not results:
        return None
    cleared = sum(1 for r in results if r.status == "CLEARED")
    return cleared / len(results)


# ── Color Palette ─────────────────────────────────────────────────────────────
PRIMARY = colors.HexColor("#065f46")       # Emerald 800
SECONDARY = colors.HexColor("#047857")     # Emerald 700
ACCENT_GREEN = colors.HexColor("#059669")  # Emerald 600
INDIGO_BAR = colors.HexColor("#4f46e5")    # Indigo 600
AMBER_BAR = colors.HexColor("#d97706")     # Amber 600
DARK_TEXT = colors.HexColor("#1c1917")     # Stone 900
MUTED_TEXT = colors.HexColor("#57534e")    # Stone 600
LIGHT_BG = colors.HexColor("#fafaf9")      # Stone 50
CARD_BG = colors.HexColor("#f5f5f4")       # Stone 100
BORDER_COLOR = colors.HexColor("#e7e5e4")  # Stone 200
RED_TEXT = colors.HexColor("#b91c1c")      # Rose 700
RED_BAR = colors.HexColor("#e11d48")       # Rose 600


# ── Vector Chart Builders ─────────────────────────────────────────────────────
def _build_eligibility_pie_chart(eligible_cos: int, blocked_cos: int) -> Drawing:
    """Build a crisp Pie Chart showing Eligible vs. Blocked role distribution."""
    d = Drawing(220, 125)
    total = eligible_cos + blocked_cos
    if total <= 0:
        d.add(String(20, 60, "No campus drive records available", fontName="Helvetica", fontSize=8.5, fillColor=MUTED_TEXT))
        return d

    pie = Pie()
    pie.x = 18
    pie.y = 18
    pie.width = 88
    pie.height = 88
    pie.data = [max(0, eligible_cos), max(0, blocked_cos)]
    pie.labels = None
    pie.slices.strokeWidth = 1
    pie.slices.strokeColor = colors.white
    pie.slices[0].fillColor = ACCENT_GREEN
    pie.slices[1].fillColor = RED_BAR
    d.add(pie)

    # Legend on the right
    elig_pct = round((eligible_cos / total) * 100)
    blk_pct = 100 - elig_pct

    d.add(Rect(122, 74, 9, 9, fillColor=ACCENT_GREEN, strokeColor=None))
    d.add(String(136, 75, f"Eligible: {eligible_cos} ({elig_pct}%)", fontName="Helvetica-Bold", fontSize=8.5, fillColor=DARK_TEXT))

    d.add(Rect(122, 52, 9, 9, fillColor=RED_BAR, strokeColor=None))
    d.add(String(136, 53, f"Blocked: {blocked_cos} ({blk_pct}%)", fontName="Helvetica-Bold", fontSize=8.5, fillColor=DARK_TEXT))

    d.add(String(122, 30, f"Total Evaluated: {total}", fontName="Helvetica", fontSize=8, fillColor=MUTED_TEXT))
    return d


def _build_readiness_bar_chart(metrics: list[tuple[str, float | None]]) -> Drawing:
    """Build a Horizontal Bar Chart (0-100) for readiness & benchmark indicators."""
    d = Drawing(540, 138)
    valid = [(label, round(float(val), 1)) for label, val in metrics if val is not None]
    if not valid:
        d.add(String(10, 68, "Insufficient assessment/platform data to plot readiness chart.", fontName="Helvetica", fontSize=8.5, fillColor=MUTED_TEXT))
        return d

    labels = [item[0] for item in valid]
    values = [min(100.0, max(0.0, item[1])) for item in valid]

    chart = HorizontalBarChart()
    chart.x = 165
    chart.y = 18
    chart.width = 335
    chart.height = 105
    chart.data = [values]
    chart.valueAxis.valueMin = 0
    chart.valueAxis.valueMax = 100
    chart.valueAxis.valueStep = 25
    chart.valueAxis.labels.fontName = "Helvetica"
    chart.valueAxis.labels.fontSize = 7.5
    chart.valueAxis.labels.fillColor = MUTED_TEXT
    chart.valueAxis.strokeColor = BORDER_COLOR

    chart.categoryAxis.categoryNames = labels
    chart.categoryAxis.labels.fontName = "Helvetica-Bold"
    chart.categoryAxis.labels.fontSize = 8
    chart.categoryAxis.labels.fillColor = DARK_TEXT
    chart.categoryAxis.labels.boxAnchor = "e"
    chart.categoryAxis.labels.dx = -6
    chart.categoryAxis.strokeColor = BORDER_COLOR

    chart.bars[0].fillColor = PRIMARY
    chart.bars[0].strokeColor = None
    chart.barLabelFormat = "%s%%"
    chart.barLabels.nudge = 8
    chart.barLabels.fontName = "Helvetica-Bold"
    chart.barLabels.fontSize = 7.5
    chart.barLabels.fillColor = DARK_TEXT

    d.add(chart)
    return d


def _build_shap_bar_chart(pos_contrib: list[dict], neg_contrib: list[dict]) -> Drawing:
    """Build a Horizontal Bar Chart showing positive & negative SHAP feature impacts."""
    items = []
    for p in pos_contrib[:3]:
        items.append((p["feature"], round(abs(float(p["impact"])), 2), True))
    for n in neg_contrib[:3]:
        items.append((n["feature"], -round(abs(float(n["impact"])), 2), False))

    d = Drawing(540, max(85, 24 * len(items) + 28))
    if not items:
        d.add(String(10, 40, "No dominant SHAP feature attributions available.", fontName="Helvetica", fontSize=8.5, fillColor=MUTED_TEXT))
        return d

    labels = [it[0][:28] for it in items]
    values = [it[1] for it in items]
    max_abs = max(abs(v) for v in values) or 1.0
    bound = round(max_abs * 1.25, 2)

    chart = HorizontalBarChart()
    chart.x = 175
    chart.y = 18
    chart.width = 320
    chart.height = max(50, 22 * len(items))
    chart.data = [values]
    chart.valueAxis.valueMin = -bound
    chart.valueAxis.valueMax = bound
    chart.valueAxis.labels.fontName = "Helvetica"
    chart.valueAxis.labels.fontSize = 7.5
    chart.valueAxis.labels.fillColor = MUTED_TEXT
    chart.valueAxis.strokeColor = BORDER_COLOR

    chart.categoryAxis.categoryNames = labels
    chart.categoryAxis.labels.fontName = "Helvetica-Bold"
    chart.categoryAxis.labels.fontSize = 7.8
    chart.categoryAxis.labels.fillColor = DARK_TEXT
    chart.categoryAxis.labels.boxAnchor = "e"
    chart.categoryAxis.labels.dx = -6
    chart.categoryAxis.strokeColor = BORDER_COLOR

    chart.bars[0].strokeColor = None
    for idx, (_, _, is_pos) in enumerate(items):
        chart.bars[(0, idx)].fillColor = ACCENT_GREEN if is_pos else RED_BAR

    d.add(chart)
    return d


def build_dossier_pdf(db: Session, student: Student) -> bytes:
    """Generate and return binary PDF bytes for a student's placement dossier."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        leftMargin=36,
        rightMargin=36,
        topMargin=32,
        bottomMargin=32,
    )

    styles = getSampleStyleSheet()

    header_title_style = ParagraphStyle(
        "HeaderTitle",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=16,
        leading=20,
        textColor=PRIMARY,
    )
    header_sub_style = ParagraphStyle(
        "HeaderSub",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8.5,
        leading=11,
        textColor=MUTED_TEXT,
    )
    section_h2 = ParagraphStyle(
        "SectionH2",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=11.5,
        leading=14,
        textColor=PRIMARY,
        spaceBefore=8,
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

    # ── Gather Live Student Data ──────────────────────────────────────────────
    diag = diagnosis(db, student)
    dev_profile = db.query(StudentDeveloperProfile).filter_by(student_id=student.id).first()
    projects = db.query(StudentProject).filter_by(student_id=student.id).all()
    internships = db.query(StudentInternship).filter_by(student_id=student.id).all()
    assessment = (
        db.query(StudentSkillAssessment)
        .filter_by(student_id=student.id)
        .order_by(StudentSkillAssessment.assessed_at.desc())
        .first()
    )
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

    eligibility_pct = (eligible_cos / total_cos * 100) if total_cos > 0 else None
    service_res = service_track.compute(eligibility_pct, student_dict(student), assess_dict, oa_rate)
    product_res = product_track.compute(cc_signal, gh_signal, proj_dicts, intern_dicts, assess_dict, oa_rate)
    tech_res = technical.compute(cc_signal, gh_signal, proj_dicts, intern_dicts, assess_dict)

    try:
        interview_res = compute_interview_readiness(
            student_dict(student), dev_dict, proj_dicts, intern_dicts, assess_dict, oa_rate
        )
    except Exception as e:
        logger.warning("Could not compute interview readiness: %s", e)
        interview_res = {}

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
            Paragraph(
                f"<b>Dossier ID:</b> BPIT-{str(student.id)[:8].upper()}<br/><b>Generated:</b> {now_str}",
                ParagraphStyle("Right", parent=header_sub_style, alignment=2),
            ),
        ],
        [
            Paragraph("Training & Placement Cell (TnP) · PlaceIQ Candidate Readiness Dossier", header_sub_style),
            Paragraph("Confidential — Live Institutional Data", ParagraphStyle("RightMuted", parent=header_sub_style, alignment=2)),
        ],
    ]
    t_header = Table(header_data, colWidths=[350, 190])
    t_header.setStyle(
        TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
            ("TOPPADDING", (0, 0), (-1, -1), 0),
        ])
    )
    story.append(t_header)
    story.append(Spacer(1, 4))
    story.append(HRFlowable(width="100%", thickness=1.5, color=PRIMARY, spaceBefore=2, spaceAfter=8))

    # ── Section 1: Candidate Academic Profile ─────────────────────────────────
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
    t_acad.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), LIGHT_BG),
            ("BOX", (0, 0), (-1, -1), 0.5, BORDER_COLOR),
            ("INNERGRID", (0, 0), (-1, -1), 0.5, BORDER_COLOR),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ])
    )
    story.append(t_acad)
    story.append(Spacer(1, 8))

    # ── Section 2: Role Eligibility Breakdown + Pie Chart ─────────────────────
    story.append(Paragraph("2. Campus Role Eligibility & Policy Summary", section_h2))
    pie_drawing = _build_eligibility_pie_chart(eligible_cos, blocked_cos)
    elig_summary_para = Paragraph(
        f"<b>Eligibility Coverage:</b> Candidate qualifies for <b>{eligible_cos}</b> out of <b>{total_cos}</b> "
        f"evaluated campus roles ({blocked_cos} blocked by cutoff/branch rules).<br/><br/>"
        f"<b>Opportunity Lockout Index:</b> {lockout_idx}%",
        cell_normal,
    )
    t_elig_banner = Table([[pie_drawing, elig_summary_para]], colWidths=[230, 310])
    t_elig_banner.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), LIGHT_BG),
            ("BOX", (0, 0), (-1, -1), 0.5, BORDER_COLOR),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 8),
            ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ])
    )
    story.append(t_elig_banner)
    story.append(Spacer(1, 6))

    co_table_rows = [
        [
            Paragraph("Company", cell_bold),
            Paragraph("Role", cell_bold),
            Paragraph("Status", cell_bold),
            Paragraph("Policy Evaluation", cell_bold),
        ]
    ]
    for c in diag.get("companies", [])[:10]:
        is_elig = c.get("status") == "ELIGIBLE"
        status_para = Paragraph("ELIGIBLE", badge_green) if is_elig else Paragraph(str(c.get("status", "BLOCKED")), badge_red)
        reasons_list = [
            f"{str(r.get('factor', '')).replace('_', ' ').title()}: {r.get('actual')} vs {r.get('operator')} {r.get('required')}"
            for r in c.get("reasons", [])
        ]
        reason_text = ", ".join(reasons_list) if reasons_list else "All academic & branch criteria met."
        co_table_rows.append([
            Paragraph(c.get("company_name", "Unknown"), cell_bold),
            Paragraph(c.get("role_name", "Software Role"), cell_normal),
            status_para,
            Paragraph(reason_text, cell_muted),
        ])

    t_cos = Table(co_table_rows, colWidths=[125, 130, 75, 210])
    t_cos.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), CARD_BG),
            ("BOX", (0, 0), (-1, -1), 0.5, BORDER_COLOR),
            ("INNERGRID", (0, 0), (-1, -1), 0.5, BORDER_COLOR),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ])
    )
    story.append(t_cos)
    story.append(Spacer(1, 8))

    # ── Section 3: Readiness & Skill Benchmarks Bar Chart ─────────────────────
    oa_pct = round(oa_pred["probability"] * 100, 1) if oa_pred.get("probability") is not None else None
    chart_metrics = [
        ("Coding & System Roles", product_res.get("score")),
        ("Aptitude & Core-CS Roles", service_res.get("score")),
        ("Core Tech & Coding", tech_res.get("score")),
        ("Interview Readiness", interview_res.get("score")),
        ("OA Clearance Odds", oa_pct),
        ("Evidence Coverage", tech_res.get("evidence_coverage")),
    ]
    bar_drawing = _build_readiness_bar_chart(chart_metrics)
    story.append(
        KeepTogether([
            Paragraph("3. Readiness & Skill Benchmark Overview (0–100 Scale)", section_h2),
            Table(
                [[bar_drawing]],
                colWidths=[540],
                style=TableStyle([
                    ("BACKGROUND", (0, 0), (-1, -1), LIGHT_BG),
                    ("BOX", (0, 0), (-1, -1), 0.5, BORDER_COLOR),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ]),
            ),
        ])
    )
    story.append(Spacer(1, 8))

    # ── Section 4: Gate 2 OA ML Prediction & SHAP Visual Bar Chart ────────────
    prob_val = oa_pred.get("probability")
    prob_str = f"{round(prob_val * 100)}%" if prob_val is not None else "Not Calibrated"
    pos_contrib = oa_shap.get("positive_contributors", []) if oa_shap.get("available") else []
    neg_contrib = oa_shap.get("negative_contributors", []) if oa_shap.get("available") else []

    shap_drawing = _build_shap_bar_chart(pos_contrib, neg_contrib)
    summary_line = oa_shap.get("summary") or "Balanced performance profile across academic and technical benchmarks."
    story.append(
        KeepTogether([
            Paragraph("4. Online Test (OA) ML Prediction & SHAP Impact Breakdown", section_h2),
            Paragraph(
                f"<b>Predicted OA Clearance Odds:</b> {prob_str} &nbsp;|&nbsp; "
                f"<b>Model Interpretation:</b> {summary_line}",
                cell_normal,
            ),
            Spacer(1, 4),
            Table(
                [[shap_drawing]],
                colWidths=[540],
                style=TableStyle([
                    ("BACKGROUND", (0, 0), (-1, -1), LIGHT_BG),
                    ("BOX", (0, 0), (-1, -1), 0.5, BORDER_COLOR),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ]),
            ),
        ])
    )
    story.append(Spacer(1, 8))

    # ── Section 5: Synced Coding Profiles, Projects & Internships ─────────────
    story.append(Paragraph("5. Synced Coding Profiles & Engineering Evidence", section_h2))

    if dev_profile:
        lc_text = (
            f"<b>LeetCode</b> ({dev_profile.leetcode_username or 'N/A'}): "
            f"{dev_profile.leetcode_total_solved or 0} solved "
            f"(E: {dev_profile.leetcode_easy or 0} / M: {dev_profile.leetcode_medium or 0} / H: {dev_profile.leetcode_hard or 0}) · "
            f"Rating: {dev_profile.leetcode_contest_rating or 'N/A'}"
        )
        gh_text = (
            f"<b>GitHub</b> ({dev_profile.github_username or 'N/A'}): "
            f"{dev_profile.github_public_repos or 0} public repos · "
            f"Activity Signal: {round(dev_profile.github_contributions_signal or 0)}/100"
        )
        t_plat = Table(
            [[Paragraph(lc_text, cell_normal), Paragraph(gh_text, cell_normal)]],
            colWidths=[270, 270],
        )
        t_plat.setStyle(
            TableStyle([
                ("BACKGROUND", (0, 0), (-1, -1), LIGHT_BG),
                ("BOX", (0, 0), (-1, -1), 0.5, BORDER_COLOR),
                ("INNERGRID", (0, 0), (-1, -1), 0.5, BORDER_COLOR),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ])
        )
        story.append(t_plat)
        story.append(Spacer(1, 5))

    evidence_rows = [
        [
            Paragraph("Project / Experience", cell_bold),
            Paragraph("Type", cell_bold),
            Paragraph("Verification Status", cell_bold),
            Paragraph("Details / Stack", cell_bold),
        ]
    ]
    for p in proj_dicts[:5]:
        v_status = p["verification_status"]
        status_para = Paragraph(v_status, badge_green) if "VERIFIED" in v_status else Paragraph(v_status, cell_muted)
        tech_note = f"Tech: {', '.join(p['tech_stack'])}" if p["tech_stack"] else "—"
        p_type = (p.get("project_type") or "PROJECT").replace("_", " ")
        evidence_rows.append([
            Paragraph(p["title"] or "Project", cell_bold),
            Paragraph(p_type, cell_normal),
            status_para,
            Paragraph(tech_note, cell_muted),
        ])

    for i in internships[:3]:
        v_status = i.verification_status or "UNVERIFIED"
        status_para = Paragraph(v_status, badge_green) if "VERIFIED" in v_status else Paragraph(v_status, cell_muted)
        evidence_rows.append([
            Paragraph(f"Internship: {i.company_name}", cell_bold),
            Paragraph(f"{i.role} ({i.duration_months}m)", cell_normal),
            status_para,
            Paragraph(i.description or "—", cell_muted),
        ])

    if len(evidence_rows) == 1:
        evidence_rows.append([
            Paragraph("No technical projects or internships recorded.", cell_muted),
            Paragraph("—", cell_muted),
            Paragraph("—", cell_muted),
            Paragraph("—", cell_muted),
        ])

    t_ev = Table(evidence_rows, colWidths=[170, 110, 110, 150])
    t_ev.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), CARD_BG),
            ("BOX", (0, 0), (-1, -1), 0.5, BORDER_COLOR),
            ("INNERGRID", (0, 0), (-1, -1), 0.5, BORDER_COLOR),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ])
    )
    story.append(t_ev)
    story.append(Spacer(1, 8))

    # ── Section 6: Action Plan (Interventions or Live Recommendations) ──────────
    action_items = []
    for a in actions[:4]:
        action_items.append((
            str(getattr(a, "type", None) or getattr(a, "factor", "Skill Prep")).replace("_", " ").title(),
            str(getattr(a, "description", None) or getattr(a, "message", "")),
            str(getattr(a, "status", "PLANNED")).upper(),
        ))

    if not action_items:
        for r in diag.get("recommendations", [])[:4]:
            msg = r.get("message") or r.get("description") or ""
            if msg:
                action_items.append((
                    str(r.get("factor") or "Action Item").replace("_", " ").title(),
                    msg,
                    str(r.get("priority") or "RECOMMENDED").upper(),
                ))

    if action_items:
        story.append(Paragraph("6. Personalized Placement Action Plan", section_h2))
        act_rows = [
            [Paragraph("Focus Area", cell_bold), Paragraph("Recommended Action", cell_bold), Paragraph("Priority / Status", cell_bold)]
        ]
        for area, desc, st in action_items:
            act_rows.append([
                Paragraph(area, cell_bold),
                Paragraph(desc, cell_normal),
                Paragraph(st, badge_green if st == "COMPLETED" else cell_muted),
            ])
        t_act = Table(act_rows, colWidths=[130, 320, 90])
        t_act.setStyle(
            TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), CARD_BG),
                ("BOX", (0, 0), (-1, -1), 0.5, BORDER_COLOR),
                ("INNERGRID", (0, 0), (-1, -1), 0.5, BORDER_COLOR),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ])
        )
        story.append(t_act)

    # ── Footer Notice ─────────────────────────────────────────────────────────
    story.append(Spacer(1, 10))
    notice_text = (
        "<i>Notice: PlaceIQ placement predictions and readiness indices are decision-support benchmarks "
        "calibrated against institutional recruitment records. Verification badges denote authenticated evidence "
        "inspected by TnP coordinators and automated GitHub/URL auditing engines.</i>"
    )
    story.append(Paragraph(notice_text, cell_muted))

    doc.build(story)
    pdf_bytes = buffer.getvalue()
    buffer.close()
    return pdf_bytes
