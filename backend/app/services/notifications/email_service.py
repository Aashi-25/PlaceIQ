"""
email_service.py — SMTP email notification service for PlaceIQ.

Sends transactional emails for:
- New TPC action plans / interventions assigned to students
- Project verification approvals / status updates
- High-priority lockout & recruitment alerts

Operates in real SMTP mode when credentials are configured, or in simulated
in-memory log mode during local demos and automated tests.
"""
from __future__ import annotations

import logging
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from datetime import datetime, timezone
from typing import Any

from app.config import settings

logger = logging.getLogger(__name__)

# In-memory store for auditing and testing sent emails
SENT_EMAILS_LOG: list[dict[str, Any]] = []


def send_email(
    to_email: str,
    subject: str,
    html_content: str,
    text_content: str | None = None,
) -> bool:
    """
    Send an email via SMTP or record to in-memory log if SMTP is not configured.

    Returns:
        bool: True if delivered or logged successfully, False if real SMTP failed.
    """
    if not to_email or not to_email.strip():
        logger.warning("send_email called with empty recipient")
        return False

    cleaned_recipient = to_email.strip()
    plain_text = text_content or html_content

    # Record in-memory audit log
    record = {
        "to": cleaned_recipient,
        "subject": subject,
        "html": html_content,
        "text": plain_text,
        "sent_at": datetime.now(timezone.utc).isoformat(),
        "mode": "SMTP" if (settings.SMTP_ENABLED and settings.SMTP_USER) else "SIMULATED",
    }
    SENT_EMAILS_LOG.append(record)

    # Check if live SMTP is active
    if not settings.SMTP_ENABLED or not settings.SMTP_USER or not settings.SMTP_PASS:
        logger.info(
            "[EMAIL SIMULATION] To: %s | Subject: %s | Time: %s",
            cleaned_recipient,
            subject,
            record["sent_at"],
        )
        return True

    # Real SMTP Delivery
    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = settings.SMTP_FROM
        msg["To"] = cleaned_recipient

        msg.attach(MIMEText(plain_text, "plain", "utf-8"))
        msg.attach(MIMEText(html_content, "html", "utf-8"))

        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=10) as server:
            server.ehlo()
            server.starttls()
            server.ehlo()
            server.login(settings.SMTP_USER, settings.SMTP_PASS)
            server.sendmail(settings.SMTP_FROM, [cleaned_recipient], msg.as_string())

        logger.info("Email delivered via SMTP to %s (Subject: %s)", cleaned_recipient, subject)
        return True

    except Exception as e:
        logger.error("Failed to send SMTP email to %s: %s", cleaned_recipient, e)
        return False


# ── Notification Templates ────────────────────────────────────────────────────

def notify_action_plan_assigned(
    to_email: str,
    student_name: str,
    action_factor: str,
    message: str,
    target_date: str | None = None,
) -> bool:
    """Send an alert when TPC assigns an action plan or remedial intervention."""
    subject = f"[PlaceIQ] New Placement Action Plan Assigned: {action_factor.replace('_', ' ').title()}"

    date_str = target_date or "Immediate"
    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
      <meta charset="utf-8">
      <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; background-color: #faf6f0; margin: 0; padding: 20px; color: #1c1917; }}
        .card {{ background-color: #ffffff; max-width: 580px; margin: 0 auto; border-radius: 20px; border: 1px solid #e7e5e4; overflow: hidden; box-shadow: 0 4px 12px rgba(0,0,0,0.05); }}
        .header {{ background-color: #065f46; color: #ffffff; padding: 24px; text-align: left; }}
        .header h1 {{ margin: 0; font-size: 20px; font-weight: 800; letter-spacing: -0.5px; }}
        .header p {{ margin: 4px 0 0; font-size: 11px; opacity: 0.85; text-transform: uppercase; letter-spacing: 1px; }}
        .content {{ padding: 24px; font-size: 13px; line-height: 1.6; }}
        .box {{ background-color: #f5f5f4; border-radius: 12px; padding: 16px; margin: 16px 0; border-left: 4px solid #047857; }}
        .footer {{ padding: 16px 24px; background-color: #fafaf9; border-top: 1px solid #f0ede8; font-size: 11px; color: #78716c; text-align: center; }}
        .btn {{ display: inline-block; padding: 10px 20px; background-color: #065f46; color: #ffffff !important; text-decoration: none; border-radius: 12px; font-weight: bold; font-size: 12px; margin-top: 12px; }}
      </style>
    </head>
    <body>
      <div class="card">
        <div class="header">
          <p>PlaceIQ Placement Intelligence</p>
          <h1>New Placement Action Plan</h1>
        </div>
        <div class="content">
          <p>Hello <strong>{student_name}</strong>,</p>
          <p>Your Training & Placement Cell (TPC) coordinator has assigned a targeted placement intervention plan to strengthen your campus recruitment profile:</p>
          
          <div class="box">
            <p style="margin: 0 0 6px;"><strong>Target Benchmark:</strong> {action_factor.replace('_', ' ').title()}</p>
            <p style="margin: 0 0 6px;"><strong>Prescribed Action:</strong> {message}</p>
            <p style="margin: 0;"><strong>Target Completion:</strong> {date_str}</p>
          </div>

          <p>Completing this action plan will directly improve your multi-track readiness indicators and unlock recruitment opportunities.</p>
          
          <a href="http://localhost:5173/interventions" class="btn">View Action Plans in Portal →</a>
        </div>
        <div class="footer">
          This is an automated notification from the PlaceIQ Placement Intelligence System.
        </div>
      </div>
    </body>
    </html>
    """.strip()

    text_content = f"""
    Hello {student_name},

    Your TPC coordinator has assigned a placement action plan:
    - Target Benchmark: {action_factor.replace('_', ' ').title()}
    - Prescribed Action: {message}
    - Target Completion: {date_str}

    Log in to PlaceIQ to review details: http://localhost:5173/interventions
    """.strip()

    return send_email(to_email, subject, html_content, text_content)


def notify_project_verified(
    to_email: str,
    student_name: str,
    project_title: str,
    verification_status: str,
    note: str | None = None,
) -> bool:
    """Send an alert when a student's technical project evidence is verified."""
    is_approved = verification_status in ("TPC_VERIFIED", "AUTO_VERIFIED")
    status_label = verification_status.replace("_", " ")

    subject = f"[PlaceIQ] Project Evidence Status Update: {project_title} ({status_label})"

    status_color = "#047857" if is_approved else "#b91c1c"
    weight_text = "Full Weighting (1.0x)" if is_approved else "Updated Evidence Weight"

    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
      <meta charset="utf-8">
      <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; background-color: #faf6f0; margin: 0; padding: 20px; color: #1c1917; }}
        .card {{ background-color: #ffffff; max-width: 580px; margin: 0 auto; border-radius: 20px; border: 1px solid #e7e5e4; overflow: hidden; box-shadow: 0 4px 12px rgba(0,0,0,0.05); }}
        .header {{ background-color: #065f46; color: #ffffff; padding: 24px; text-align: left; }}
        .header h1 {{ margin: 0; font-size: 20px; font-weight: 800; letter-spacing: -0.5px; }}
        .header p {{ margin: 4px 0 0; font-size: 11px; opacity: 0.85; text-transform: uppercase; letter-spacing: 1px; }}
        .content {{ padding: 24px; font-size: 13px; line-height: 1.6; }}
        .box {{ background-color: #f5f5f4; border-radius: 12px; padding: 16px; margin: 16px 0; border-left: 4px solid {status_color}; }}
        .footer {{ padding: 16px 24px; background-color: #fafaf9; border-top: 1px solid #f0ede8; font-size: 11px; color: #78716c; text-align: center; }}
        .btn {{ display: inline-block; padding: 10px 20px; background-color: #065f46; color: #ffffff !important; text-decoration: none; border-radius: 12px; font-weight: bold; font-size: 12px; margin-top: 12px; }}
      </style>
    </head>
    <body>
      <div class="card">
        <div class="header">
          <p>PlaceIQ Placement Intelligence</p>
          <h1>Project Evidence Audit Update</h1>
        </div>
        <div class="content">
          <p>Hello <strong>{student_name}</strong>,</p>
          <p>Your submitted technical evidence has been reviewed:</p>
          
          <div class="box">
            <p style="margin: 0 0 6px;"><strong>Project:</strong> {project_title}</p>
            <p style="margin: 0 0 6px;"><strong>Status:</strong> <span style="color: {status_color}; font-weight: bold;">{status_label}</span> ({weight_text})</p>
            {f'<p style="margin: 0;"><strong>Audit Notes:</strong> {note}</p>' if note else ''}
          </div>

          <p>Your technical readiness and evidence coverage indicators have been refreshed in your candidate profile.</p>
          
          <a href="http://localhost:5173/student/profile" class="btn">View Profile Evidence →</a>
        </div>
        <div class="footer">
          This is an automated notification from the PlaceIQ Placement Intelligence System.
        </div>
      </div>
    </body>
    </html>
    """.strip()

    text_content = f"""
    Hello {student_name},

    Your project evidence has been reviewed:
    - Project: {project_title}
    - Status: {status_label} ({weight_text})
    {f"- Note: {note}" if note else ""}

    View updated scores: http://localhost:5173/student/profile
    """.strip()

    return send_email(to_email, subject, html_content, text_content)
