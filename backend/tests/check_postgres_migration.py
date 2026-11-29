"""Isolated migration smoke check using a local PostgreSQL installation.

Run from backend: .venv/Scripts/python.exe -m tests.check_postgres_migration
Creates and stops its own temporary cluster; never uses DATABASE_URL.
"""
from pathlib import Path
import shutil
import subprocess
from uuid import uuid4
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session


def main():
    root = (Path.cwd() / ".postgres-check").resolve()
    root.mkdir(exist_ok=True)
    cluster = (root / str(uuid4())).resolve()
    if cluster.parent != root:
        raise RuntimeError("Invalid test directory")
    cluster.mkdir()
    data = cluster / "data"
    flags = subprocess.CREATE_NO_WINDOW if hasattr(subprocess, "CREATE_NO_WINDOW") else 0
    def run(*args):
        # A daemon can inherit pipes on Windows and prevent communicate() from returning.
        with (cluster / "command.log").open("w") as log:
            result = subprocess.run(args, stdout=log, stderr=subprocess.STDOUT, creationflags=flags, timeout=45)
        if result.returncode:
            raise RuntimeError((cluster / "command.log").read_text())
    started = False
    engine = None
    try:
        run(shutil.which("initdb"), "-D", str(data), "-U", "placeiq_test", "-A", "trust", "--no-locale", "--encoding=UTF8")
        run(shutil.which("pg_ctl"), "-D", str(data), "-l", str(cluster / "server.log"), "-o", "-h 127.0.0.1 -p 55439", "-w", "start")
        started = True
        engine = create_engine("postgresql://placeiq_test@127.0.0.1:55439/postgres")
        student_id = uuid4()
        with engine.begin() as connection:
            connection.execute(text("CREATE ROLE anon"))
            connection.execute(text("CREATE ROLE authenticated"))
            connection.execute(text("CREATE TABLE students (id uuid PRIMARY KEY, name varchar(200) NOT NULL, enrollment_no varchar(50) UNIQUE NOT NULL, email varchar(200), department varchar(100), semester integer, risk_level varchar(10), created_at timestamp DEFAULT now(), updated_at timestamp DEFAULT now())"))
            connection.execute(text("INSERT INTO students(id,name,enrollment_no,department) VALUES (:id,'Legacy Student','001','CSE')"), {"id": student_id})
        from app import migrate
        migrate.engine = engine
        migrate.migrate()
        migrate.migrate()
        from app.models.tables import Student
        from app.services.ingestion import ingest, hash_roll
        from app.services.diagnosis import diagnosis
        with Session(engine) as db:
            legacy = db.get(Student, student_id)
            assert legacy.hashed_roll_no == hash_roll("001")
            assert legacy.branch == "CSE" and legacy.cgpa is None
            assert db.execute(text("SELECT count(*) FROM placeiq_schema_versions")).scalar() == 1
            for kind in ("students", "company-criteria", "company-visits", "oa-results", "recruitment-rounds"):
                from app.services.ingestion import parse_file
                path = Path("examples") / (kind + ".csv")
                rows, warnings = parse_file(path.read_bytes(), path.name, kind)
                report = ingest(db, kind, rows, warnings)
                assert report["rows_rejected"] == 0, report
            db.commit()
            result = diagnosis(db, db.get(Student, student_id))
            assert result["eligibility"]["lockout_index"] == 50
            assert len(result["funnel"]["history"]) == 2
            assert result["funnel"]["oa_readiness"]["status"] == "DEMO_MODEL"
            assert result["funnel"]["oa_readiness"]["is_synthetic"] is True
        with engine.connect() as connection:
            assert connection.execute(text("SELECT relrowsecurity FROM pg_class WHERE relname='students'")).scalar()
            assert not connection.execute(text("SELECT has_table_privilege('authenticated','students','SELECT')")).scalar()
        print("PostgreSQL migration, legacy preservation, idempotence, RLS and complete import/diagnosis flow passed")
    finally:
        if engine:
            engine.dispose()
        if started:
            run(shutil.which("pg_ctl"), "-D", str(data), "-m", "fast", "-w", "stop")
        # Delete only this tool-created cluster under the verified test root.
        if cluster.resolve().parent == root and root.parent == Path.cwd().resolve():
            shutil.rmtree(cluster)


if __name__ == "__main__":
    main()
