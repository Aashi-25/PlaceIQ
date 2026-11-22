import pytest
from uuid import uuid4
from fastapi.testclient import TestClient

from app.db import get_db
from app.auth import get_current_user
from app.main import app
from app.models.tables import Student
from app.services.ingestion import hash_roll


@pytest.fixture
def mock_student(db):
    s = Student(
        id=uuid4(),
        hashed_roll_no=hash_roll("CHAT_TEST_01"),
        name="Gagan Sharma",
        branch="CSE",
        batch=2026,
        cgpa=8.2,
        marks_10=85.0,
        marks_12=58.0,
        active_backlogs=0,
    )
    db.add(s)
    db.commit()
    db.refresh(s)
    return s


def test_student_chat_lockout_question(db, mock_student):
    def fake_user():
        return {
            "id": str(uuid4()),
            "email": "gagan@placeiq.edu",
            "role": "STUDENT",
            "student_id": str(mock_student.id),
        }

    app.dependency_overrides[get_db] = lambda: db
    app.dependency_overrides[get_current_user] = fake_user

    client = TestClient(app)
    response = client.post(
        "/api/chat",
        json={"question": "Why am I locked out of TCS?", "context_type": "student"},
    )

    app.dependency_overrides.clear()

    assert response.status_code == 200
    data = response.json()
    assert "answer" in data
    assert data["role"] == "STUDENT"
    assert data["context_type"] == "student"
    assert "Lockout" in data["answer"] or "TCS" in data["answer"] or len(data["answer"]) > 20


def test_tpc_chat_cohort_question(db, mock_student):
    def fake_tpc():
        return {
            "id": str(uuid4()),
            "email": "tpc@placeiq.edu",
            "role": "TPC_COORDINATOR",
            "student_id": None,
        }

    app.dependency_overrides[get_db] = lambda: db
    app.dependency_overrides[get_current_user] = fake_tpc

    client = TestClient(app)
    response = client.post(
        "/api/chat",
        json={"question": "What is the cohort lockout risk?", "context_type": "cohort"},
    )

    app.dependency_overrides.clear()

    assert response.status_code == 200
    data = response.json()
    assert "answer" in data
    assert data["role"] == "TPC_COORDINATOR"
    assert data["context_type"] == "cohort"
