import pytest
from uuid import uuid4
from fastapi.testclient import TestClient

from app.db import get_db
from app.auth import get_current_user
from app.main import app
from app.models.tables import Student
from app.models.placement import StudentProject, StudentSkillAssessment
from app.services.ingestion import hash_roll
from app.services.pdf.dossier_generator import build_dossier_pdf


@pytest.fixture
def test_student(db):
    s = Student(
        id=uuid4(),
        hashed_roll_no=hash_roll("PDF_TEST_01"),
        name="Ananya Verma",
        branch="CSE",
        batch=2026,
        cgpa=8.8,
        marks_10=92.0,
        marks_12=88.5,
        active_backlogs=0,
    )
    db.add(s)
    db.commit()
    db.refresh(s)

    p = StudentProject(
        id=uuid4(),
        student_id=s.id,
        title="Microservices Placement Portal",
        project_type="FULL_STACK",
        verified=True,
        verification_status="TPC_VERIFIED",
    )
    db.add(p)

    a = StudentSkillAssessment(
        id=uuid4(),
        student_id=s.id,
        dsa_score=85.0,
        dbms_score=78.0,
        os_score=74.0,
        aptitude_score=80.0,
    )
    db.add(a)

    from app.models.tables import Intervention
    from datetime import date
    act = Intervention(
        id=uuid4(),
        student_id=s.id,
        teacher_id="coord-1",
        type="DSA_PRACTICE",
        description="Solve 50 graph problems",
        scheduled_date=date.today(),
        status="planned",
    )
    db.add(act)
    db.commit()
    return s


def test_build_dossier_pdf(db, test_student):
    pdf_bytes = build_dossier_pdf(db, test_student)
    assert isinstance(pdf_bytes, bytes)
    assert len(pdf_bytes) > 1000
    # PDF magic number header: %PDF
    assert pdf_bytes.startswith(b"%PDF")


def test_student_export_pdf_endpoint(db, test_student):
    def fake_student():
        return {
            "id": str(uuid4()),
            "email": "ananya@placeiq.edu",
            "role": "STUDENT",
            "student_id": str(test_student.id),
        }

    app.dependency_overrides[get_db] = lambda: db
    app.dependency_overrides[get_current_user] = fake_student

    client = TestClient(app)
    resp = client.get("/api/student/export-pdf")
    app.dependency_overrides.clear()

    assert resp.status_code == 200
    assert resp.headers["content-type"] == "application/pdf"
    assert "attachment;" in resp.headers["content-disposition"]
    assert resp.content.startswith(b"%PDF")


def test_tpc_export_pdf_endpoint(db, test_student):
    def fake_tpc():
        return {
            "id": str(uuid4()),
            "email": "coordinator@placeiq.edu",
            "role": "TPC_COORDINATOR",
        }

    app.dependency_overrides[get_db] = lambda: db
    app.dependency_overrides[get_current_user] = fake_tpc

    client = TestClient(app)
    resp = client.get(f"/api/tpc/students/{test_student.id}/export-pdf")
    app.dependency_overrides.clear()

    assert resp.status_code == 200
    assert resp.headers["content-type"] == "application/pdf"
    assert resp.content.startswith(b"%PDF")


def test_build_dossier_docx_and_endpoints(db, test_student):
    import io
    import zipfile
    from app.services.reports.dossier_docx import build_dossier_docx, DOCX_MIME

    docx_bytes = build_dossier_docx(db, test_student)
    assert isinstance(docx_bytes, bytes)
    assert docx_bytes.startswith(b"PK")
    with zipfile.ZipFile(io.BytesIO(docx_bytes)) as archive:
        names = set(archive.namelist())
        assert "word/document.xml" in names
        assert "word/footer0.xml" in names
        assert "word/footer1.xml" in names
        assert "word/footer2.xml" in names
        doc_xml = archive.read("word/document.xml").decode("utf-8")
        assert "Ananya Verma" in doc_xml

    identity = {"id": str(uuid4()), "email": "ananya@placeiq.edu", "role": "STUDENT", "student_id": str(test_student.id)}
    app.dependency_overrides[get_db] = lambda: db
    app.dependency_overrides[get_current_user] = lambda: identity
    try:
        client = TestClient(app)
        own = client.get("/api/student/export-docx")
        assert own.status_code == 200
        assert own.headers["content-type"] == DOCX_MIME
        assert own.content.startswith(b"PK")

        shared_own = client.get(f"/api/students/{test_student.id}/dossier/docx")
        assert shared_own.status_code == 200
        assert shared_own.content.startswith(b"PK")

        other = client.get(f"/api/students/{uuid4()}/dossier/docx")
        assert other.status_code == 403
        assert client.get(f"/api/tpc/students/{test_student.id}/export-docx").status_code == 403

        identity.update(role="TPC_COORDINATOR", student_id=None)
        staff_res = client.get(f"/api/tpc/students/{test_student.id}/export-docx")
        assert staff_res.status_code == 200
        assert staff_res.headers["content-type"] == DOCX_MIME
        assert staff_res.content.startswith(b"PK")

        staff_shared = client.get(f"/api/students/{test_student.id}/dossier/docx")
        assert staff_shared.status_code == 200
        assert staff_shared.content.startswith(b"PK")
    finally:
        app.dependency_overrides.clear()
