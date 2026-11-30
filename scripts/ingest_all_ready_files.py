"""
ingest_all_ready_files.py
=========================
Directly ingests the 5 verified CSV files into the connected PostgreSQL/Supabase database
using PlaceIQ's native ingestion pipeline (parse_file + ingest).
"""

import sys
from pathlib import Path

# Add backend directory to path
backend_dir = Path(r"c:\Users\Dell\Desktop\Minor\PlaceIQ\backend")
sys.path.insert(0, str(backend_dir))

from app.db import SessionLocal
from app.services.ingestion import parse_file, ingest
from app.models.tables import Student, AuditLog
from app.models.placement import Company, CompanyVisit, RecruitmentRoundResult, StudentSkillAssessment, ImportRun

DATA_DIR = Path(r"c:\Users\Dell\Desktop\Minor\PlaceIQ\scripts\ready_for_upload")

STEPS = [
    ("company-criteria", DATA_DIR / "00_company_criteria.csv"),
    ("students", DATA_DIR / "01_students.csv"),
    ("company-visits", DATA_DIR / "03_company_visits.csv"),
    ("skill-assessments", DATA_DIR / "02_skill_assessments.csv"),
    ("recruitment-rounds", DATA_DIR / "04_oa_results.csv"),
]

def main():
    db = SessionLocal()
    print("Connecting to database...")

    for kind, path in STEPS:
        print("\n" + "=" * 60)
        print(f"Processing '{kind}' from {path.name}...")
        
        if not path.exists():
            print(f"Error: {path} does not exist!")
            continue

        with open(path, "rb") as f:
            content = f.read()

        try:
            rows, warnings = parse_file(content, path.name, kind)
            print(f"Parsed {len(rows)} rows. Ingesting...")
            
            report = ingest(db, kind, rows, warnings)
            db.commit()
            
            print(f"Accepted: {report.get('rows_accepted')}/{report.get('rows_received')}")
            if report.get("errors"):
                print(f"Errors ({len(report['errors'])}):", report["errors"][:3])
            if report.get("warnings"):
                print("Warnings:", report["warnings"])
        except Exception as e:
            db.rollback()
            print(f"Failed to ingest {kind}: {e}")

    # Final verification counts
    print("\n" + "=" * 60)
    print("FINAL DATABASE ROW COUNTS:")
    print(f"  Students:            {db.query(Student).count()}")
    print(f"  Companies:           {db.query(Company).count()}")
    print(f"  Company Visits:      {db.query(CompanyVisit).count()}")
    print(f"  Skill Assessments:   {db.query(StudentSkillAssessment).count()}")
    print(f"  Round Results (OA):  {db.query(RecruitmentRoundResult).count()}")
    print("=" * 60)

    db.close()

if __name__ == "__main__":
    main()
