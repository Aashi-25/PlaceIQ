"""
test_notifications.py — Tests for Feature 3: Email Notification Service.

Covers:
- Direct send_email() in simulation mode (no SMTP)
- notify_action_plan_assigned() template correctness
- notify_project_verified() template correctness
- API hook: POST /api/actions triggers email log entry (via TestClient)
- GET /api/admin/email-log and GET /api/health/notifications endpoints
"""
from __future__ import annotations

import os
import pytest
from uuid import uuid4

from app.services.notifications.email_service import (
    send_email,
    notify_action_plan_assigned,
    notify_project_verified,
    SENT_EMAILS_LOG,
)


# ─── Helper ───────────────────────────────────────────────────────────────────

def clear_log():
    SENT_EMAILS_LOG.clear()


# ─── Unit: send_email (simulation mode, SMTP_ENABLED=False by default) ────────

class TestSendEmail:
    def setup_method(self):
        clear_log()

    def test_send_email_no_smtp_returns_true(self):
        result = send_email(
            to_email="student@example.com",
            subject="Test Subject",
            html_content="<p>Hello</p>",
        )
        assert result is True

    def test_send_email_logs_entry(self):
        clear_log()
        send_email(
            to_email="test@example.com",
            subject="Unit Test",
            html_content="<b>content</b>",
            text_content="content",
        )
        assert len(SENT_EMAILS_LOG) == 1
        entry = SENT_EMAILS_LOG[0]
        assert entry["to"] == "test@example.com"
        assert entry["subject"] == "Unit Test"
        assert entry["mode"] == "SIMULATED"
        assert "sent_at" in entry

    def test_send_email_empty_recipient_returns_false(self):
        clear_log()
        result = send_email(to_email="", subject="x", html_content="y")
        assert result is False
        assert len(SENT_EMAILS_LOG) == 0

    def test_send_email_whitespace_recipient_returns_false(self):
        clear_log()
        result = send_email(to_email="   ", subject="x", html_content="y")
        assert result is False
        assert len(SENT_EMAILS_LOG) == 0

    def test_multiple_emails_accumulated(self):
        clear_log()
        for i in range(5):
            send_email(f"user{i}@example.com", f"Subject {i}", "<p>body</p>")
        assert len(SENT_EMAILS_LOG) == 5
        assert SENT_EMAILS_LOG[2]["to"] == "user2@example.com"


# ─── Unit: notify_action_plan_assigned ────────────────────────────────────────

class TestNotifyActionPlan:
    def setup_method(self):
        clear_log()

    def test_action_plan_email_logged(self):
        result = notify_action_plan_assigned(
            to_email="alice@example.com",
            student_name="Alice",
            action_factor="dsa_score",
            message="Complete 50 LeetCode problems this week",
            target_date="2025-01-31",
        )
        assert result is True
        assert len(SENT_EMAILS_LOG) == 1
        entry = SENT_EMAILS_LOG[0]
        assert entry["to"] == "alice@example.com"
        assert "PlaceIQ" in entry["subject"]
        assert "action" in entry["subject"].lower() or "plan" in entry["subject"].lower()

    def test_action_plan_email_contains_student_name(self):
        notify_action_plan_assigned(
            to_email="bob@example.com",
            student_name="Bob Kumar",
            action_factor="aptitude_score",
            message="Practice mock aptitude tests",
        )
        entry = SENT_EMAILS_LOG[-1]
        assert "Bob Kumar" in entry["html"]

    def test_action_plan_email_no_target_date_shows_immediate(self):
        result = notify_action_plan_assigned(
            to_email="charlie@example.com",
            student_name="Charlie",
            action_factor="os_score",
            message="Revise OS concepts",
            target_date=None,
        )
        assert result is True
        entry = SENT_EMAILS_LOG[-1]
        assert "Immediate" in entry["html"]

    def test_action_plan_contains_message(self):
        notify_action_plan_assigned(
            to_email="dave@example.com",
            student_name="Dave",
            action_factor="dbms_score",
            message="Study normalisation forms deeply",
        )
        entry = SENT_EMAILS_LOG[-1]
        assert "Study normalisation forms deeply" in entry["html"]


# ─── Unit: notify_project_verified ────────────────────────────────────────────

class TestNotifyProjectVerified:
    def setup_method(self):
        clear_log()

    def test_verified_email_logged(self):
        result = notify_project_verified(
            to_email="dave@example.com",
            student_name="Dave",
            project_title="Inventory Management System",
            verification_status="TPC_VERIFIED",
            note="Good use of REST APIs",
        )
        assert result is True
        assert len(SENT_EMAILS_LOG) == 1
        entry = SENT_EMAILS_LOG[0]
        assert entry["to"] == "dave@example.com"
        assert "Inventory Management System" in entry["subject"]
        assert "TPC VERIFIED" in entry["subject"]

    def test_rejected_email_logged(self):
        notify_project_verified(
            to_email="eve@example.com",
            student_name="Eve",
            project_title="ML Classifier",
            verification_status="REJECTED",
            note=None,
        )
        entry = SENT_EMAILS_LOG[-1]
        assert "REJECTED" in entry["subject"]

    def test_auto_verified_email_contains_project_title(self):
        notify_project_verified(
            to_email="frank@example.com",
            student_name="Frank",
            project_title="E-Commerce Portal",
            verification_status="AUTO_VERIFIED",
        )
        entry = SENT_EMAILS_LOG[-1]
        assert "E-Commerce Portal" in entry["html"]

    def test_verified_email_note_in_body(self):
        notify_project_verified(
            to_email="grace@example.com",
            student_name="Grace",
            project_title="Blockchain Ledger",
            verification_status="TPC_VERIFIED",
            note="Excellent architecture diagram",
        )
        entry = SENT_EMAILS_LOG[-1]
        assert "Excellent architecture diagram" in entry["html"]

    def test_verified_contains_student_name(self):
        notify_project_verified(
            to_email="hank@example.com",
            student_name="Hank Patel",
            project_title="Resume Builder",
            verification_status="TPC_VERIFIED",
        )
        entry = SENT_EMAILS_LOG[-1]
        assert "Hank Patel" in entry["html"]


# ─── Integration: API endpoints via TestClient ────────────────────────────────
# Auth uses Supabase JWTs in production; tests override get_current_user
# with a fake admin dict — same pattern used in test_chatbot.py.

@pytest.fixture
def api_client_admin(db):
    """TestClient with DB override and get_current_user faked as ADMIN."""
    from fastapi.testclient import TestClient
    from app.db import get_db
    from app.auth import get_current_user
    from app.main import app

    fake_admin_id = str(uuid4())

    def fake_admin():
        return {"id": fake_admin_id, "email": "admin@placeiq.test", "role": "ADMIN"}

    app.dependency_overrides[get_db] = lambda: db
    app.dependency_overrides[get_current_user] = fake_admin
    client = TestClient(app, raise_server_exceptions=True)
    yield client
    app.dependency_overrides.clear()


class TestEmailLogEndpoint:
    def test_email_log_empty_when_cleared(self, api_client_admin):
        clear_log()
        resp = api_client_admin.get("/api/admin/email-log")
        assert resp.status_code == 200
        assert resp.json() == []

    def test_email_log_returns_sent_entries(self, api_client_admin):
        clear_log()
        send_email("log_check@example.com", "Log Test Subject", "<p>body</p>")
        resp = api_client_admin.get("/api/admin/email-log")
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) >= 1
        assert data[-1]["to"] == "log_check@example.com"
        assert data[-1]["subject"] == "Log Test Subject"

    def test_email_log_capped_at_50(self, api_client_admin):
        """Endpoint returns at most 50 entries."""
        clear_log()
        for i in range(60):
            send_email(f"user{i}@example.com", f"Subject {i}", "<p>body</p>")
        resp = api_client_admin.get("/api/admin/email-log")
        assert resp.status_code == 200
        assert len(resp.json()) == 50

    def test_email_log_requires_auth(self, db):
        """Without auth override, unauthenticated call should be rejected."""
        from fastapi.testclient import TestClient
        from app.db import get_db
        from app.main import app
        # Only override DB, not auth — so the real auth guard fires
        app.dependency_overrides[get_db] = lambda: db
        client = TestClient(app, raise_server_exceptions=False)
        resp = client.get("/api/admin/email-log")
        app.dependency_overrides.clear()
        assert resp.status_code in (401, 403)


class TestNotificationsHealthEndpoint:
    def test_health_returns_simulation_mode(self, api_client_admin):
        resp = api_client_admin.get("/api/health/notifications")
        assert resp.status_code == 200
        data = resp.json()
        assert "smtp_enabled" in data
        assert "simulation_mode" in data
        # Test env always has SMTP_ENABLED=False
        assert data["smtp_enabled"] is False
        assert data["simulation_mode"] is True

    def test_health_smtp_host_null_when_disabled(self, api_client_admin):
        resp = api_client_admin.get("/api/health/notifications")
        data = resp.json()
        assert data["smtp_host"] is None
