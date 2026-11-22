"""
project_verifier.py — Orchestrates automated project verification.

Combines live URL availability checking and GitHub repository inspection
into a single automated audit report and status determination.
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from sqlalchemy.orm import Session

from app.models.placement import StudentProject
from app.services.verification.url_checker import check_live_url
from app.services.verification.github_inspector import inspect_github_repo

logger = logging.getLogger(__name__)


def auto_verify_project(
    project: StudentProject,
    apply: bool = False,
    db: Session | None = None,
) -> dict:
    """
    Run automated inspection on a student project's live URL and GitHub repo.

    Args:
        project: StudentProject model instance
        apply: whether to persist AUTO_VERIFIED status directly if checks pass
        db: SQLAlchemy session (required if apply=True)

    Returns:
        dict: Inspection report with live URL audit, GitHub audit, and verdict.
    """
    url_result = check_live_url(project.live_url)
    gh_result = inspect_github_repo(project.github_url)

    # Determine automated verdict
    has_live = url_result.get("is_live", False)
    has_gh = gh_result.get("exists", False)
    is_fork = gh_result.get("is_fork", False)

    if has_live and has_gh:
        verdict = "PASSED_FULL"
        recommended_status = "AUTO_VERIFIED"
        confidence = "HIGH"
        summary = (
            f"Deployment active ({url_result.get('status_code')}, {url_result.get('response_time_ms')}ms) "
            f"and GitHub authenticated ({gh_result.get('owner')}/{gh_result.get('repo_name')}, {gh_result.get('primary_language') or 'Code'})."
        )
    elif has_gh:
        verdict = "PASSED_REPO_ONLY"
        recommended_status = "AUTO_VERIFIED"
        confidence = "MEDIUM"
        fork_note = " (Forked Repo)" if is_fork else ""
        summary = (
            f"GitHub authenticated ({gh_result.get('owner')}/{gh_result.get('repo_name')}, {gh_result.get('primary_language') or 'Code'}{fork_note}). "
            f"{url_result.get('reason')}"
        )
    elif has_live:
        verdict = "PASSED_LIVE_ONLY"
        recommended_status = "AUTO_VERIFIED"
        confidence = "MEDIUM"
        summary = (
            f"Deployment active ({url_result.get('status_code')}, {url_result.get('response_time_ms')}ms). "
            f"{gh_result.get('reason')}"
        )
    else:
        verdict = "FAILED"
        recommended_status = "UNVERIFIED"
        confidence = "LOW"
        summary = f"Neither live deployment nor public repository could be verified. {url_result.get('reason')} {gh_result.get('reason')}"

    # If apply=True and verdict passed, update project directly
    applied = False
    if apply and db is not None and verdict in ("PASSED_FULL", "PASSED_REPO_ONLY", "PASSED_LIVE_ONLY"):
        project.verification_status = "AUTO_VERIFIED"
        project.verified = True
        project.verification_source = "AUTO_INSPECTOR"
        project.verified_by = "System Auto-Inspector"
        project.verified_at = datetime.now(timezone.utc)
        project.verification_note = summary
        db.commit()
        db.refresh(project)
        applied = True

    return {
        "project_id": str(project.id),
        "title": project.title,
        "verdict": verdict,
        "recommended_status": recommended_status,
        "confidence": confidence,
        "applied": applied,
        "current_status": project.verification_status,
        "summary": summary,
        "live_url_check": url_result,
        "github_check": gh_result,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
