"""
acciojob_to_placeiq.py
======================
Converts AccioJob CSV export → PlaceIQ-compatible CSVs.

USAGE:
    python scripts/acciojob_to_placeiq.py

OUTPUT FILES (drop them into PlaceIQ UploadData page):
    scripts/output/01_students.csv           → Upload as "students"
    scripts/output/02_skill_assessments.csv  → Upload as "skill-assessments"
    scripts/output/03_oa_results.csv         → Upload as "recruitment-rounds"  (MANUAL fill required)
    scripts/output/04_company_visits.csv     → Upload as "company-visits"      (MANUAL fill required)

WHAT GETS AUTO-FILLED from AccioJob data:
    name, email, branch, batch, roll_no (uses email prefix as proxy)

WHAT YOU MUST FILL MANUALLY (open the CSV and fill for the students you know):
    students:          cgpa, marks_10, marks_12, active_backlogs, roll_no (real one)
    oa_results:        status (CLEARED / NOT_CLEARED) for each student per company
"""

import csv
import os
from pathlib import Path

# ── CONFIG ────────────────────────────────────────────────────────────────────
INPUT_CSV = Path(__file__).parent.parent / (
    r"C:\Users\Dell\.gemini\antigravity\brain\c82159b6-12d9-4bc9-aee8-0a190014eaa9"
    r"\.user_uploaded\media_1795948623191_900db2d2.csv"
)
# Use the 368-student file (all branches). Change to media_...192... for CS-only.
INPUT_CSV = Path(
    r"C:\Users\Dell\.gemini\antigravity\brain\c82159b6-12d9-4bc9-aee8-0a190014eaa9"
    r"\.user_uploaded\media_1795948623191_900db2d2.csv"
)

OUTPUT_DIR = Path(__file__).parent / "output"
OUTPUT_DIR.mkdir(exist_ok=True)

ASSESSMENT_DATE = "2026-11-01"   # approximate date of AccioJob mock tests
ASSESSMENT_SOURCE = "AccioJob_MockTest_Nov2026"

# ── BRANCH NORMALISATION ──────────────────────────────────────────────────────
BRANCH_MAP = {
    "computer science": "CSE",
    "it": "IT",
    "electrical": "ECE",
    "electronics": "ECE",
    "others": "GEN",
}

def norm_branch(raw: str) -> str:
    return BRANCH_MAP.get(raw.strip().lower(), raw.strip().upper())

# ── ROLL-NO PROXY ─────────────────────────────────────────────────────────────
# We have no real roll numbers in AccioJob export.
# Strategy: use email-prefix + phone suffix as a stable unique key.
# When you get real roll numbers from TPC, run a replace on this column.
def proxy_roll(name: str, email: str, phone: str) -> str:
    email_prefix = email.split("@")[0].strip()[:20]
    phone_suffix = phone.strip()[-4:] if phone.strip() else "0000"
    return f"AJ_{email_prefix}_{phone_suffix}".upper()

# ── LOAD AccioJob CSV ─────────────────────────────────────────────────────────
def load_acciojob(path: Path) -> list[dict]:
    with open(path, encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))

# ── GENERATE students.csv ─────────────────────────────────────────────────────
def write_students(rows: list[dict], out: Path):
    """
    PlaceIQ students schema:
        roll_no, name, branch, batch, cgpa, marks_10, marks_12, active_backlogs
    cgpa / marks_10 / marks_12 / active_backlogs → LEFT BLANK for manual fill.
    """
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow([
            "roll_no", "name", "branch", "batch",
            "cgpa",          # FILL MANUALLY
            "marks_10",      # FILL MANUALLY
            "marks_12",      # FILL MANUALLY
            "active_backlogs",  # FILL MANUALLY
            "email",         # extra context column (ignored by PlaceIQ ingestion)
            "phone",         # extra context column (ignored by PlaceIQ ingestion)
        ])
        for r in rows:
            name   = r.get("Name", "").strip()
            email  = r.get("Email", "").strip()
            phone  = r.get("Phone Number", "").strip()
            branch = norm_branch(r.get("Branch", ""))
            batch  = r.get("Batch", "2027").strip()
            roll   = proxy_roll(name, email, phone)
            if not name:
                continue
            w.writerow([roll, name, branch, batch, "", "", "", "", email, phone])
    print(f"[students]  → {out}  ({sum(1 for r in rows if r.get('Name','').strip())} rows)")


# ── GENERATE skill_assessments.csv ────────────────────────────────────────────
def write_assessments(rows: list[dict], out: Path):
    """
    PlaceIQ skill-assessments schema:
        roll_no, dsa_score, dbms_score, os_score, cn_score, oop_score,
        system_design_score, aptitude_score, reasoning_score,
        assessment_source, assessed_at

    AccioJob gives us "Skills Tested" (a count, not individual scores).
    We set aptitude_score = Skills_Tested / 20 * 100  (rough proxy, 20 max skills).
    You can overwrite individual rows with actual scores from the PDF reports.

    Students with 0 Skills Tested are skipped (no score data at all).
    """
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow([
            "roll_no", "dsa_score", "aptitude_score", "reasoning_score",
            "assessment_source", "assessed_at",
            # leaving dbms/os/cn/oop/system_design blank — AccioJob doesn't test these separately
        ])
        written = 0
        for r in rows:
            name  = r.get("Name", "").strip()
            email = r.get("Email", "").strip()
            phone = r.get("Phone Number", "").strip()
            if not name:
                continue
            skills_tested = int(r.get("Skills Tested", 0) or 0)
            company_tests = int(r.get("Company Tests", 0) or 0)
            if skills_tested == 0:
                continue  # no test data at all, skip
            roll = proxy_roll(name, email, phone)
            # Proxy scoring from engagement counts
            # aptitude_score: normalize Skills Tested out of 20 max
            aptitude_proxy = round(min(skills_tested / 20.0, 1.0) * 100, 1)
            # dsa_score: company tests taken as proxy (more company tests = higher DSA engagement)
            dsa_proxy = round(min(company_tests / 16.0, 1.0) * 100, 1)  # 16 = observed max
            w.writerow([roll, dsa_proxy, aptitude_proxy, "", ASSESSMENT_SOURCE, ASSESSMENT_DATE])
            written += 1
    print(f"[assessments] → {out}  ({written} rows with data)")


# ── GENERATE company_visits.csv ───────────────────────────────────────────────
def write_company_visits(out: Path):
    """
    You must have company criteria imported first. This template pre-fills the
    4 companies visible in the AccioJob mock OA reports. Fill visit_date.
    """
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["company_name", "role_name", "visit_date", "academic_year"])
        companies = [
            ("Go Trust",         "SDE Intern",         "2026-12-15", "2026-27"),
            ("Majid Al Futtaim", "Software Engineer",  "2026-12-20", "2026-27"),
            ("FarEye",           "Software Engineer",  "2027-01-10", "2026-27"),
            ("Marichi Labs",     "Frontend Developer", "2027-01-15", "2026-27"),
        ]
        for row in companies:
            w.writerow(row)
    print(f"[company-visits] → {out}  (4 rows — update dates to match actual campus visits)")


# ── GENERATE oa_results.csv ───────────────────────────────────────────────────
def write_oa_results(rows: list[dict], out: Path):
    """
    THE MOST IMPORTANT FILE for ML training. Each row = one student × one company OA.
    'status' column = CLEARED or NOT_CLEARED — YOU MUST FILL THIS MANUALLY.

    Strategy: pre-fill every student who took ≥1 company test.
    Status is left blank intentionally — fill from actual results.
    """
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow([
            "roll_no", "company_name", "role_name", "visit_date",
            "round_name", "round_order", "appeared",
            "status",       # ← FILL THIS: CLEARED or NOT_CLEARED
            "student_name", # context only, ignored by ingestion
        ])
        companies = [
            ("Go Trust",         "SDE Intern",         "2026-12-15"),
            ("Majid Al Futtaim", "Software Engineer",  "2026-12-20"),
            ("FarEye",           "Software Engineer",  "2027-01-10"),
            ("Marichi Labs",     "Frontend Developer", "2027-01-15"),
        ]
        written = 0
        for r in rows:
            name  = r.get("Name", "").strip()
            email = r.get("Email", "").strip()
            phone = r.get("Phone Number", "").strip()
            if not name:
                continue
            companies_test_given = int(r.get("Companies Test Given", 0) or 0)
            if companies_test_given == 0:
                continue  # student didn't sit any company OA, skip
            roll = proxy_roll(name, email, phone)
            # Add one row per company they may have appeared in (you'll prune rows that don't apply)
            # For now just the first company as a stub — extend as needed
            company_name, role_name, visit_date = companies[0]
            w.writerow([
                roll, company_name, role_name, visit_date,
                "OA", 1, "TRUE",
                "",   # ← FILL STATUS HERE
                name,
            ])
            written += 1
    print(f"[oa-results]  → {out}  ({written} rows — STATUS COLUMN IS BLANK, FILL MANUALLY)")


# ── MAIN ──────────────────────────────────────────────────────────────────────
def main():
    if not INPUT_CSV.exists():
        print(f"ERROR: Input file not found: {INPUT_CSV}")
        return

    rows = load_acciojob(INPUT_CSV)
    print(f"Loaded {len(rows)} students from AccioJob export\n")

    write_students(rows,    OUTPUT_DIR / "01_students.csv")
    write_assessments(rows, OUTPUT_DIR / "02_skill_assessments.csv")
    write_company_visits(   OUTPUT_DIR / "03_company_visits.csv")
    write_oa_results(rows,  OUTPUT_DIR / "04_oa_results.csv")

    print("\n── NEXT STEPS ──────────────────────────────────────────────────────")
    print("1. OPEN  scripts/output/01_students.csv")
    print("   FILL  cgpa, marks_10, marks_12, active_backlogs for students you know")
    print("   REPLACE roll_no (AJ_...) with real roll numbers from TPC sheet")
    print()
    print("2. OPEN  scripts/output/04_oa_results.csv")
    print("   FILL  'status' column: CLEARED or NOT_CLEARED per student")
    print("   This is the ML training label — even 20 students with real outcomes")
    print("   are enough to start improving the model.")
    print()
    print("3. UPLOAD ORDER on PlaceIQ UploadData page:")
    print("   a) company-criteria  (add companies manually via UI first)")
    print("   b) students          → 01_students.csv")
    print("   c) company-visits    → 03_company_visits.csv")
    print("   d) skill-assessments → 02_skill_assessments.csv")
    print("   e) recruitment-rounds → 04_oa_results.csv  (after filling status)")
    print()
    print("4. Run ML training once you have ≥20 CLEARED + ≥20 NOT_CLEARED rows.")

if __name__ == "__main__":
    main()
