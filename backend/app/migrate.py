"""Versioned, transactional PostgreSQL migration. Run from backend: python -m app.migrate."""
from sqlalchemy import text, inspect
from app.db import engine, Base
import app.models.tables
import app.models.placement
from app.services.ingestion import hash_roll

VERSION = "001_placeiq"
VERSION_2 = "002_student_evidence"
VERSION_3 = "003_platform_cache"


def migrate():
    if engine.dialect.name != "postgresql":
        raise RuntimeError("Production migrations require PostgreSQL")
    with engine.begin() as connection:
        connection.execute(text("SELECT pg_advisory_xact_lock(74192026)"))
        connection.execute(text("CREATE TABLE IF NOT EXISTS placeiq_schema_versions (version text PRIMARY KEY, applied_at timestamptz DEFAULT now())"))
        if connection.execute(text("SELECT 1 FROM placeiq_schema_versions WHERE version=:v"), {"v": VERSION}).scalar():
            print("PlaceIQ schema is current")
        else:
            if inspect(connection).has_table("students"):
                for name, sql_type in {"hashed_roll_no": "varchar(64)", "branch": "varchar(100)", "batch": "integer",
                                       "cgpa": "double precision", "marks_10": "double precision", "marks_12": "double precision", "active_backlogs": "integer"}.items():
                    connection.execute(text(f"ALTER TABLE students ADD COLUMN IF NOT EXISTS {name} {sql_type}"))
                connection.execute(text("ALTER TABLE students ALTER COLUMN enrollment_no DROP NOT NULL"))
                rows = connection.execute(text("SELECT id, enrollment_no FROM students WHERE hashed_roll_no IS NULL AND enrollment_no IS NOT NULL")).all()
                for row in rows:
                    connection.execute(text("UPDATE students SET hashed_roll_no=:hashed WHERE id=:id"), {"hashed": hash_roll(row.enrollment_no), "id": row.id})
                connection.execute(text("UPDATE students SET branch=department WHERE branch IS NULL"))
            Base.metadata.create_all(connection)
            connection.execute(text("CREATE UNIQUE INDEX IF NOT EXISTS uq_students_hashed_roll ON students (hashed_roll_no)"))
            connection.execute(text("ALTER TABLE students ADD CONSTRAINT placeiq_student_ranges CHECK ((cgpa IS NULL OR cgpa BETWEEN 0 AND 10) AND (marks_10 IS NULL OR marks_10 BETWEEN 0 AND 100) AND (marks_12 IS NULL OR marks_12 BETWEEN 0 AND 100) AND (active_backlogs IS NULL OR active_backlogs >= 0))"))
            # Browser Supabase clients must use the authorized FastAPI API for these tables.
            for table in Base.metadata.tables:
                connection.execute(text(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY"))
                connection.execute(text(f"REVOKE ALL ON TABLE {table} FROM anon, authenticated"))
            connection.execute(text("INSERT INTO placeiq_schema_versions(version) VALUES (:v)"), {"v": VERSION})
            print("Applied 001_placeiq; existing records retained")

        # ── V2: Student skill evidence tables ──────────────────
        if connection.execute(text("SELECT 1 FROM placeiq_schema_versions WHERE version=:v"), {"v": VERSION_2}).scalar():
            print("Student evidence tables are current")
        else:
            # create_all is additive — only creates tables that don't exist
            Base.metadata.create_all(connection)
            for table in ("student_developer_profiles", "student_projects", "student_internships", "student_skill_assessments"):
                if inspect(connection).has_table(table):
                    connection.execute(text(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY"))
                    connection.execute(text(f"REVOKE ALL ON TABLE {table} FROM anon, authenticated"))
            connection.execute(text("INSERT INTO placeiq_schema_versions(version) VALUES (:v)"), {"v": VERSION_2})
            print("Applied 002_student_evidence; new tables created")

        # ── V3: Platform caching and raw snapshots ────────────
        if connection.execute(text("SELECT 1 FROM placeiq_schema_versions WHERE version=:v"), {"v": VERSION_3}).scalar():
            print("Platform cache schema is current")
        else:
            if inspect(connection).has_table("student_developer_profiles"):
                for col, col_type in (
                    ("codeforces_solved_count", "integer"),
                    ("sync_status", "jsonb"),
                    ("raw_snapshot", "jsonb"),
                ):
                    connection.execute(text(f"ALTER TABLE student_developer_profiles ADD COLUMN IF NOT EXISTS {col} {col_type}"))
            connection.execute(text("INSERT INTO placeiq_schema_versions(version) VALUES (:v)"), {"v": VERSION_3})
            print("Applied 003_platform_cache; added cache and snapshot columns")

        # ── V4: Evidence verification workflow ────────────────
        VERSION_4 = "004_evidence_verification"
        if connection.execute(text("SELECT 1 FROM placeiq_schema_versions WHERE version=:v"), {"v": VERSION_4}).scalar():
            print("Evidence verification schema is current")
        else:
            if inspect(connection).has_table("student_projects"):
                for col, col_type in (
                    ("verification_status", "varchar(20) DEFAULT 'UNVERIFIED'"),
                    ("verified_by", "varchar(100)"),
                    ("verified_at", "timestamptz"),
                    ("verification_note", "text"),
                ):
                    connection.execute(text(f"ALTER TABLE student_projects ADD COLUMN IF NOT EXISTS {col} {col_type}"))
            if inspect(connection).has_table("student_internships"):
                for col, col_type in (
                    ("verified_by", "varchar(100)"),
                    ("verified_at", "timestamptz"),
                    ("verification_note", "text"),
                ):
                    connection.execute(text(f"ALTER TABLE student_internships ADD COLUMN IF NOT EXISTS {col} {col_type}"))
            connection.execute(text("INSERT INTO placeiq_schema_versions(version) VALUES (:v)"), {"v": VERSION_4})
        # ── V5: OA Provenance & Platform Snapshots ───────────
        VERSION_5 = "005_provenance_and_platform_snapshots"
        if connection.execute(text("SELECT 1 FROM placeiq_schema_versions WHERE version=:v"), {"v": VERSION_5}).scalar():
            print("Provenance and platform snapshots schema is current")
        else:
            if inspect(connection).has_table("recruitment_round_results"):
                connection.execute(text("ALTER TABLE recruitment_round_results ADD COLUMN IF NOT EXISTS source_type varchar(30) DEFAULT 'INSTITUTIONAL'"))
                # Tag existing seeded historical students as SYNTHETIC_DEMO
                connection.execute(text("""
                    UPDATE recruitment_round_results
                    SET source_type = 'SYNTHETIC_DEMO'
                    WHERE student_id IN (
                        SELECT id FROM students 
                        WHERE name LIKE 'Historical Student%' OR hashed_roll_no LIKE '%HIST%'
                    )
                """))
            Base.metadata.create_all(connection)
            if inspect(connection).has_table("student_platform_snapshots"):
                connection.execute(text("ALTER TABLE student_platform_snapshots ENABLE ROW LEVEL SECURITY"))
                connection.execute(text("REVOKE ALL ON TABLE student_platform_snapshots FROM anon, authenticated"))
            connection.execute(text("INSERT INTO placeiq_schema_versions(version) VALUES (:v)"), {"v": VERSION_5})
            print("Applied 005_provenance_and_platform_snapshots; added source_type and snapshots table")


if __name__ == "__main__":
    migrate()


