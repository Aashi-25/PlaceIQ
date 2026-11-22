"""
github_inspector.py — Automated inspection of GitHub project repositories.

Extracts owner/repo from student's github_url and queries the public GitHub REST API
to verify existence, activity, primary language, commit freshness, and fork status.
"""
from __future__ import annotations

import logging
import re
from datetime import datetime, timezone
from typing import Optional
from urllib.parse import urlparse
import requests

logger = logging.getLogger(__name__)

DEFAULT_TIMEOUT = 5
USER_AGENT = "PlaceIQ-Project-Verifier/1.0 (+https://placeiq.edu)"


def parse_github_url(url: str | None) -> tuple[Optional[str], Optional[str]]:
    """
    Extract (owner, repo) from various GitHub URL formats:
      - https://github.com/owner/repo
      - https://github.com/owner/repo.git
      - github.com/owner/repo
      - https://github.com/owner/repo/tree/main
    """
    if not url or not url.strip():
        return None, None

    cleaned = url.strip()
    if not cleaned.startswith(("http://", "https://")):
        cleaned = "https://" + cleaned

    parsed = urlparse(cleaned)
    if "github.com" not in parsed.netloc.lower():
        return None, None

    parts = [p for p in parsed.path.strip("/").split("/") if p]
    if len(parts) >= 2:
        owner = parts[0]
        repo = re.sub(r"\.git$", "", parts[1])
        return owner, repo

    return None, None


def inspect_github_repo(url: str | None, timeout: int = DEFAULT_TIMEOUT) -> dict:
    """
    Inspect a GitHub repository URL using the GitHub API.

    Returns:
        dict:
            - checked (bool): whether inspection ran
            - url (str | None): repository URL
            - exists (bool): whether repo exists and is public
            - owner (str | None)
            - repo_name (str | None)
            - is_fork (bool)
            - primary_language (str | None)
            - stars (int | None)
            - forks (int | None)
            - open_issues (int | None)
            - default_branch (str | None)
            - last_push (str | None): ISO timestamp of last commit push
            - days_since_last_push (int | None)
            - reason (str): human-readable summary
    """
    owner, repo = parse_github_url(url)
    if not owner or not repo:
        return {
            "checked": False,
            "url": url,
            "exists": False,
            "owner": None,
            "repo_name": None,
            "is_fork": False,
            "primary_language": None,
            "stars": None,
            "forks": None,
            "open_issues": None,
            "default_branch": None,
            "last_push": None,
            "days_since_last_push": None,
            "reason": "No valid GitHub repository URL provided.",
        }

    api_url = f"https://api.github.com/repos/{owner}/{repo}"
    headers = {
        "User-Agent": USER_AGENT,
        "Accept": "application/vnd.github.v3+json",
    }

    try:
        resp = requests.get(api_url, headers=headers, timeout=timeout)
        if resp.status_code == 404:
            return {
                "checked": True,
                "url": url,
                "exists": False,
                "owner": owner,
                "repo_name": repo,
                "is_fork": False,
                "primary_language": None,
                "stars": None,
                "forks": None,
                "open_issues": None,
                "default_branch": None,
                "last_push": None,
                "days_since_last_push": None,
                "reason": f"GitHub repository {owner}/{repo} not found (private or deleted).",
            }

        if resp.status_code == 403 and "rate limit" in resp.text.lower():
            logger.warning("GitHub API rate limit exceeded")
            return {
                "checked": True,
                "url": url,
                "exists": True,  # URL syntax is valid
                "owner": owner,
                "repo_name": repo,
                "is_fork": False,
                "primary_language": None,
                "stars": None,
                "forks": None,
                "open_issues": None,
                "default_branch": None,
                "last_push": None,
                "days_since_last_push": None,
                "reason": f"GitHub repository recognized as {owner}/{repo} (API rate-limited).",
            }

        if resp.status_code != 200:
            return {
                "checked": True,
                "url": url,
                "exists": False,
                "owner": owner,
                "repo_name": repo,
                "is_fork": False,
                "primary_language": None,
                "stars": None,
                "forks": None,
                "open_issues": None,
                "default_branch": None,
                "last_push": None,
                "days_since_last_push": None,
                "reason": f"GitHub API responded with status {resp.status_code}.",
            }

        data = resp.json()
        is_fork = bool(data.get("fork", False))
        lang = data.get("language")
        stars = data.get("stargazers_count", 0)
        forks = data.get("forks_count", 0)
        open_issues = data.get("open_issues_count", 0)
        branch = data.get("default_branch", "main")
        pushed_at = data.get("pushed_at")

        days_since = None
        if pushed_at:
            try:
                push_dt = datetime.fromisoformat(pushed_at.replace("Z", "+00:00"))
                days_since = max(0, (datetime.now(timezone.utc) - push_dt).days)
            except Exception:
                pass

        details = []
        if lang:
            details.append(f"Primary: {lang}")
        if is_fork:
            details.append("Forked repo")
        else:
            details.append("Original repository")
        if stars > 0:
            details.append(f"{stars} ★")
        if days_since is not None:
            details.append(f"pushed {days_since}d ago")

        reason = f"Public repository verified ({', '.join(details)})."

        return {
            "checked": True,
            "url": url,
            "exists": True,
            "owner": owner,
            "repo_name": repo,
            "is_fork": is_fork,
            "primary_language": lang,
            "stars": stars,
            "forks": forks,
            "open_issues": open_issues,
            "default_branch": branch,
            "last_push": pushed_at,
            "days_since_last_push": days_since,
            "reason": reason,
        }

    except requests.exceptions.Timeout:
        return {
            "checked": True,
            "url": url,
            "exists": False,
            "owner": owner,
            "repo_name": repo,
            "is_fork": False,
            "primary_language": None,
            "stars": None,
            "forks": None,
            "open_issues": None,
            "default_branch": None,
            "last_push": None,
            "days_since_last_push": None,
            "reason": f"GitHub API request timed out after {timeout}s.",
        }
    except Exception as e:
        logger.warning("Error inspecting GitHub repository %s: %s", url, e)
        return {
            "checked": True,
            "url": url,
            "exists": False,
            "owner": owner,
            "repo_name": repo,
            "is_fork": False,
            "primary_language": None,
            "stars": None,
            "forks": None,
            "open_issues": None,
            "default_branch": None,
            "last_push": None,
            "days_since_last_push": None,
            "reason": f"Inspection error: {str(e)}",
        }
