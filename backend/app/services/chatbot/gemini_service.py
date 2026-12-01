"""
gemini_service.py — Placement Copilot powered by Google Gemini

Builds a rich, role-aware context from live DB + ML data and feeds it
to Gemini with a strict system prompt so responses are always grounded
in real PlaceIQ placement data.
"""
from __future__ import annotations

import json
import logging
import re
import urllib.error
import urllib.request
from typing import Optional

from sqlalchemy.orm import Session

from app.config import settings
from app.ml.predict import predict_oa_readiness
from app.models.placement import (
    StudentDeveloperProfile,
    StudentInternship,
    StudentProject,
    StudentSkillAssessment,
)
from app.models.tables import Student
from app.services.diagnosis import company_catalog, diagnosis, student_dict
from app.services.eligibility import evaluate, lockout
from app.services.explainability.shap_service import explain_oa_prediction

logger = logging.getLogger(__name__)

# ── System prompt ─────────────────────────────────────────────────────────────

SYSTEM_PROMPT = """
You are "Placement Copilot", an AI assistant embedded in PlaceIQ —
a placement intelligence system used by engineering colleges in India.

Your ONLY job is to answer questions about:
- Student placement readiness (OA odds, skill assessments, eligibility)
- Campus recruitment processes (visiting companies, criteria, rounds)
- Practical next steps to improve placement outcomes (coding, CS fundamentals, projects)
- Cohort-level analytics for TPC coordinators and admins
- Understanding PlaceIQ diagnostics (eligibility rules, OA ML probability, SHAP attributions)

RULES:
1. Never answer questions unrelated to placements, education, or career development.
2. Always be specific — cite the exact live numbers, company names, and scores from the context provided.
3. If data is missing, say so honestly. Never invent numbers, companies, or scores.
4. Never classify companies into "product-based" vs "service-based" tracks; refer to specific company names, roles, and skill requirements instead.
5. When the user asks to summarize their placement profile, respond with a clear, well-written paragraph (3–5 sentences) weaving together their academics, role eligibility, coding/project evidence, OA prediction, and top next step.
6. Use Indian engineering college terminology (CTC, PPO, OA, TPC, CGPA, backlogs, board marks).
7. Refer to the student by their first name when addressing them directly.
8. For TPC/Admin queries, give cohort-level insights, not individual student details.
9. "Opportunity Lockout Index" means the percentage of visiting company roles the student is INELIGIBLE for due to academic or branch cutoffs. Higher = more restricted.
10. SHAP values explain the ML model's OA probability prediction — positive SHAP helps odds, negative SHAP lowers odds.

Respond in a helpful, concise, encouraging tone.
""".strip()


def _fmt(val, suffix="", none_text="N/A"):
    return f"{val}{suffix}" if val is not None else none_text


def build_student_context(db: Session, student: Student) -> str:
    """Assemble a rich text snapshot of a single student for Gemini context."""
    diag = diagnosis(db, student)
    summary = diag.get("eligibility", {})
    companies = diag.get("companies", [])
    history = diag.get("funnel", {}).get("history", [])

    dev: Optional[StudentDeveloperProfile] = (
        db.query(StudentDeveloperProfile).filter_by(student_id=student.id).first()
    )
    projects = db.query(StudentProject).filter_by(student_id=student.id).all()
    internships = db.query(StudentInternship).filter_by(student_id=student.id).all()
    assessment: Optional[StudentSkillAssessment] = (
        db.query(StudentSkillAssessment)
        .filter_by(student_id=student.id)
        .order_by(StudentSkillAssessment.assessed_at.desc())
        .first()
    )

    try:
        oa_pred = predict_oa_readiness(db, student.id)
    except Exception:
        oa_pred = {}

    try:
        oa_shap = explain_oa_prediction(db, student.id)
    except Exception:
        oa_shap = {}

    eligible_list = [f"{c.get('company_name')} ({c.get('role_name')})" for c in companies if c.get("status") == "ELIGIBLE"]
    blocked_list = [f"{c.get('company_name')} ({c.get('role_name')})" for c in companies if c.get("status") == "BLOCKED"]
    pending_list = [f"{c.get('company_name')} ({c.get('role_name')})" for c in companies if c.get("status") == "UNKNOWN"]

    lines = [
        "=== STUDENT PROFILE ===",
        f"Name: {student.name or 'Student'}",
        f"Branch: {student.branch or 'N/A'}  |  Batch: {student.batch or 'N/A'}",
        f"CGPA: {_fmt(student.cgpa)}  |  10th: {_fmt(student.marks_10, '%')}  |  12th: {_fmt(student.marks_12, '%')}",
        f"Active backlogs: {_fmt(student.active_backlogs)}",
        "",
        "=== ROLE ELIGIBILITY SUMMARY ===",
        f"Eligible roles: {summary.get('eligible_companies', 0)} / {summary.get('total_companies', 0)}",
        f"Blocked roles: {summary.get('blocked_companies', 0)}  |  Needs verification: {summary.get('unknown_companies', 0)}",
        f"Lockout Index: {summary.get('lockout_index', 'N/A')}%",
        f"Eligible sample: {', '.join(eligible_list[:6]) or 'None'}",
        f"Blocked sample: {', '.join(blocked_list[:6]) or 'None'}",
        f"Needs verification sample: {', '.join(pending_list[:6]) or 'None'}",
        "",
        "=== OA ML PREDICTION & SHAP ===",
        f"Predicted OA Clearance Odds: {oa_pred.get('score', 'N/A')}% (Confidence: {oa_pred.get('confidence', 'N/A')})",
    ]
    if oa_shap.get("available"):
        pos = [f"{p['feature']} (+{abs(p['impact']):.2f})" for p in oa_shap.get("positive_contributors", [])]
        neg = [f"{n['feature']} (-{abs(n['impact']):.2f})" for n in oa_shap.get("negative_contributors", [])]
        lines.append(f"Helping factors: {', '.join(pos) or 'None'}")
        lines.append(f"Holding-back factors: {', '.join(neg) or 'None'}")

    lines.append("")
    lines.append("=== COMPANY ELIGIBILITY DETAILS ===")
    for c in companies:
        cname = c.get("company_name", "Unknown")
        rname = c.get("role_name", "Role")
        st = c.get("status", "UNKNOWN")
        reasons_list = [f"{r['factor']} ({r['actual']} vs {r['operator']} {r['required']})" for r in c.get("reasons", [])]
        missing_list = c.get("missing", [])
        detail = f" — {', '.join(reasons_list)}" if reasons_list else (f" — {', '.join(missing_list)}" if missing_list else "")
        lines.append(f"  {cname} [{rname}]: {st}{detail}")

    lines.append("")
    lines.append("=== DEVELOPER PROFILE ===")
    if dev:
        lines.append(
            f"LeetCode: {_fmt(dev.leetcode_total_solved)} solved "
            f"(Easy {_fmt(dev.leetcode_easy)}, Med {_fmt(dev.leetcode_medium)}, Hard {_fmt(dev.leetcode_hard)}, Rating {_fmt(dev.leetcode_contest_rating)})"
        )
        lines.append(
            f"GitHub: {_fmt(dev.github_public_repos)} repos  |  Activity Signal: {_fmt(dev.github_contributions_signal, '/100')}"
        )
        if dev.codeforces_rating or dev.codechef_rating:
            lines.append(f"Codeforces: {_fmt(dev.codeforces_rating)}  |  CodeChef: {_fmt(dev.codechef_rating)}")
    else:
        lines.append("No developer profile connected yet.")

    lines.append("")
    lines.append(f"=== PROJECTS ({len(projects)}) ===")
    for p in projects:
        lines.append(f"  [{p.verification_status}] {p.title} — {p.description or 'No description'}")
        if p.tech_stack:
            lines.append(f"    Tech: {p.tech_stack}")

    lines.append("")
    lines.append(f"=== INTERNSHIPS ({len(internships)}) ===")
    for i in internships:
        lines.append(f"  [{i.verification_status}] {i.company_name} — {i.role} ({i.duration_months} months)")

    lines.append("")
    lines.append("=== SKILL ASSESSMENT ===")
    if assessment:
        lines.append(
            f"DSA: {_fmt(assessment.dsa_score)}/100  |  DBMS: {_fmt(assessment.dbms_score)}/100  |  "
            f"OS: {_fmt(assessment.os_score)}/100  |  CN: {_fmt(assessment.cn_score)}/100  |  "
            f"OOP: {_fmt(assessment.oop_score)}/100"
        )
        lines.append(
            f"Aptitude: {_fmt(assessment.aptitude_score)}/100  |  Reasoning: {_fmt(assessment.reasoning_score)}/100"
        )
    else:
        lines.append("No skill assessment taken yet.")

    lines.append("")
    lines.append(f"=== OA / INTERVIEW HISTORY ({len(history)}) ===")
    for r in history:
        lines.append(f"  {r.get('company_name')} — {r.get('round_name')}: {r.get('status')}")

    return "\n".join(lines)


def build_cohort_context(db: Session) -> str:
    """Assemble cohort-level aggregate stats for TPC/Admin context."""
    catalog = company_catalog(db)
    students = db.query(Student).all()
    total = len(students)

    if total == 0:
        return "No active students in the cohort."

    backlogs = sum(1 for s in students if (s.active_backlogs or 0) > 0)
    low_cgpa = sum(1 for s in students if s.cgpa is not None and s.cgpa < 6.0)
    low_12th = sum(1 for s in students if s.marks_12 is not None and s.marks_12 < 60)

    total_blocked = 0
    for s in students:
        prof = student_dict(s)
        evals = [{**c, **evaluate(prof, c["criteria"])} for c in catalog]
        lk = lockout(evals)
        total_blocked += lk.get("blocked_companies", 0)

    avg_lockout = round(total_blocked / total, 2) if total else 0

    from collections import Counter

    branch_counts = Counter(s.branch for s in students if s.branch)

    lines = [
        "=== COHORT OVERVIEW ===",
        f"Total active students: {total}",
        f"Students with active backlogs: {backlogs} ({round(backlogs/total*100)}%)",
        f"Students with CGPA < 6.0: {low_cgpa} ({round(low_cgpa/total*100)}%)",
        f"Students with 12th marks < 60%: {low_12th} ({round(low_12th/total*100)}%)",
        f"Average roles blocked per student: {avg_lockout}",
        "",
        "=== BRANCH DISTRIBUTION ===",
    ]
    for branch, count in branch_counts.most_common():
        lines.append(f"  {branch}: {count} students")

    lines.append("")
    lines.append(f"=== VISITING COMPANIES ({len(catalog)}) ===")
    for c in catalog:
        crit = c.get("criteria")
        if crit:
            lines.append(
                f"  {c.get('company_name')} ({c.get('role_name')}): CGPA≥{_fmt(crit.get('min_cgpa'))}  "
                f"10th≥{_fmt(crit.get('min_10th'), '%')}  12th≥{_fmt(crit.get('min_12th'), '%')}  "
                f"Backlogs≤{_fmt(crit.get('max_active_backlogs'))}"
            )
        else:
            lines.append(f"  {c.get('company_name')}: No criteria set")

    return "\n".join(lines)


# ── Live context-driven fallback (zero hardcoded fake numbers/companies) ──────

def _extract(pattern: str, text: str, default: str = "N/A") -> str:
    m = re.search(pattern, text)
    return m.group(1).strip() if m else default


def _generate_fallback_response(question: str, context: str, role: str) -> str:
    """Generate an accurate, live-data-driven answer directly from context if Gemini API is unavailable."""
    q_lower = question.lower()

    if role == "STUDENT":
        name = _extract(r"Name:\s*(.+)", context, "there")
        first_name = name.split()[0] if name and name != "there" else "there"
        branch = _extract(r"Branch:\s*([^\s|]+)", context)
        cgpa = _extract(r"CGPA:\s*([^\s|]+)", context)
        m10 = _extract(r"10th:\s*([^\s|]+)", context)
        m12 = _extract(r"12th:\s*([^\s|]+)", context)
        backlogs = _extract(r"Active backlogs:\s*(.+)", context, "0")
        elig_ratio = _extract(r"Eligible roles:\s*(.+)", context, "0 / 0")
        blocked_count = _extract(r"Blocked roles:\s*(\d+)", context, "0")
        pending_count = _extract(r"Needs verification:\s*(\d+)", context, "0")
        blocked_sample = _extract(r"Blocked sample:\s*(.+)", context, "None")
        pending_sample = _extract(r"Needs verification sample:\s*(.+)", context, "None")
        oa_odds = _extract(r"Predicted OA Clearance Odds:\s*([^\s(]+)", context, "N/A")
        helping = _extract(r"Helping factors:\s*(.+)", context, "None")
        hurdles = _extract(r"Holding-back factors:\s*(.+)", context, "None")
        lc_line = _extract(r"LeetCode:\s*(.+)", context, "Not connected")
        gh_line = _extract(r"GitHub:\s*(.+)", context, "Not connected")
        proj_count = _extract(r"=== PROJECTS \((\d+)\)", context, "0")
        intern_count = _extract(r"=== INTERNSHIPS \((\d+)\)", context, "0")

        if any(w in q_lower for w in ["summarize", "summary", "profile", "overview"]):
            return (
                f"Hi {first_name}, your PlaceIQ profile ({branch}, CGPA {cgpa}, 10th {m10}, 12th {m12}, "
                f"{backlogs} active backlogs) currently qualifies for **{elig_ratio}** evaluated campus roles, "
                f"with **{blocked_count}** blocked by policy cutoffs and **{pending_count}** pending verification. "
                f"Your ML-predicted Online Assessment (OA) clearance probability stands at **{oa_odds}**"
                + (f", lifted primarily by {helping}" if helping != "None" else "")
                + (f" and tempered by {hurdles}" if hurdles != "None" else "")
                + f". On the technical evidence side, you have **{proj_count} project(s)** and **{intern_count} internship(s)** recorded"
                + (f", LeetCode ({lc_line})" if lc_line != "Not connected" else "")
                + (f", and GitHub ({gh_line})" if gh_line != "Not connected" else "")
                + ". Focusing next on any pending verification items, closing gaps in your lowest-scoring fundamentals, and adding verified project/interview evidence will strengthen your overall readiness."
            )

        if any(w in q_lower for w in ["lock", "blocked", "ineligible", "criteria", "qualify"]):
            return (
                f"Based on your current academic record (CGPA **{cgpa}**, 10th **{m10}**, 12th **{m12}**, "
                f"Branch **{branch}**, Backlogs **{backlogs}**), you are eligible for **{elig_ratio}** roles, "
                f"explicitly blocked from **{blocked_count}** role(s) ({blocked_sample}), and **{pending_count}** role(s) "
                f"are awaiting manual/missing-field verification ({pending_sample}). "
                "Check the **Companies & Roles** page under the **Blocked** and **Needs Verification** tabs to see the exact rule for each role."
            )

        if any(w in q_lower for w in ["dsa", "oa", "test", "score", "shap", "chance", "prediction"]):
            return (
                f"Your predicted Online Assessment (OA) clearance probability is **{oa_odds}**. "
                + (f"Your top positive drivers are **{helping}**. " if helping != "None" else "")
                + (f"The main factor pulling your odds down is **{hurdles}**. " if hurdles != "None" else "No major negative SHAP drivers were flagged. ")
                + "Improving your aptitude/reasoning speed and completing institutional skill assessments will directly raise this probability."
            )

        return (
            f"Hi {first_name}, here is a snapshot of your placement readiness: you qualify for **{elig_ratio}** campus roles "
            f"({blocked_count} blocked, {pending_count} pending verification), with an OA clearance estimate of **{oa_odds}**, "
            f"**{proj_count} project(s)**, and **{intern_count} internship(s)** logged. "
            "To keep improving this week, focus on clearing any holding-back areas (" + hurdles + "), "
            "keeping your coding practice consistent, and verifying your project links in **Coding & Projects**."
        )

    # TPC / Admin cohort fallback
    total_students = _extract(r"Total active students:\s*(\d+)", context, "0")
    backlogs_line = _extract(r"Students with active backlogs:\s*(.+)", context, "N/A")
    low_cgpa_line = _extract(r"Students with CGPA < 6\.0:\s*(.+)", context, "N/A")
    low_12th_line = _extract(r"Students with 12th marks < 60%:\s*(.+)", context, "N/A")
    avg_lk = _extract(r"Average roles blocked per student:\s*(.+)", context, "N/A")

    return (
        f"Across the active cohort of **{total_students} students**, **{backlogs_line}** have active backlogs, "
        f"**{low_cgpa_line}** have a CGPA below 6.0, and **{low_12th_line}** have 12th marks under 60%, resulting in an "
        f"average of **{avg_lk} blocked roles per student**. Prioritizing backlog clearance, targeted aptitude/CS coaching, "
        "and completing pending academic field verifications will unlock the most campus opportunities for restricted students."
    )


# ── Main answer function ──────────────────────────────────────────────────────

def answer_placement_question(
    question: str,
    context: str,
    role: str,
) -> str:
    """
    Call Google Gemini with the placement context + user question via REST API.
    Falls back cleanly to live-context analysis if the API key is missing or unreachable.
    """
    if not settings.GEMINI_API_KEY:
        logger.info("GEMINI_API_KEY not set. Serving via live-context fallback.")
        return _generate_fallback_response(question, context, role)

    role_note = {
        "STUDENT": "The user is a STUDENT asking about their own placement readiness.",
        "TPC_COORDINATOR": "The user is a TPC COORDINATOR asking about their cohort.",
        "ADMIN": "The user is a SYSTEM ADMIN asking about the overall cohort.",
    }.get(role, "The user is a placement stakeholder.")

    prompt = f"""
{SYSTEM_PROMPT}

{role_note}

--- LIVE PLACEMENT DATA ---
{context}
--- END DATA ---

User question:
{question}
""".strip()

    payload = json.dumps({
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.4, "maxOutputTokens": 900},
    }).encode("utf-8")

    for model_name in ["gemini-2.5-flash", "gemini-2.0-flash", "gemini-1.5-flash"]:
        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={settings.GEMINI_API_KEY}"
            req = urllib.request.Request(
                url,
                data=payload,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=12) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                candidates = data.get("candidates", [])
                if candidates:
                    parts = candidates[0].get("content", {}).get("parts", [])
                    if parts and "text" in parts[0]:
                        return parts[0]["text"]
        except Exception as err:
            logger.warning("Gemini REST model %s failed or timed out: %s", model_name, err)

    return _generate_fallback_response(question, context, role)
