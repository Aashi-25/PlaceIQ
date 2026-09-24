"""GitHub public profile fetch, repository analysis, caching, and project evidence signal.

Uses the GitHub REST API (v3, unauthenticated).
Fetches:
- Public repositories
- Repository metadata (descriptions, update recency, stars)
- Languages used across repositories
- Project activity signal

IMPORTANT: Follower count is NOT used as a major technical-readiness signal.
The scoring focuses on engineering practice: language diversity, documentation
presence (descriptions/readmes), and recency of updates.

Includes:
- In-memory TTL caching (15 minutes)
- Clean summary payload for sync response
- Strictly no private credentials or personal access tokens required
"""
import logging
import time
from datetime import datetime, timezone
from typing import Any

import httpx

logger = logging.getLogger(__name__)

GITHUB_API = "https://api.github.com"
CACHE_TTL_SECONDS = 900  # 15 minutes

# In-memory cache: username -> (timestamp, data)
_CACHE: dict[str, tuple[float, dict[str, Any]]] = {}


def clear_cache(username: str | None = None) -> None:
    """Clear cached profile for a username, or all if None."""
    if username:
        _CACHE.pop(username.lower(), None)
    else:
        _CACHE.clear()


async def fetch_profile(username: str, force_refresh: bool = False) -> dict[str, Any] | None:
    """Fetch GitHub public profile and recent repos with caching. Returns None on failure."""
    from app.services.platforms.url_parser import extract_platform_handle
    clean_user = extract_platform_handle("github", username)
    if not clean_user:
        return None

    cache_key = clean_user.lower()
    now = time.time()

    if not force_refresh and cache_key in _CACHE:
        cached_time, cached_data = _CACHE[cache_key]
        if now - cached_time < CACHE_TTL_SECONDS:
            logger.info("Using cached GitHub profile for %s", clean_user)
            return cached_data

    headers = {
        "Accept": "application/vnd.github.v3+json",
        "User-Agent": "PlaceIQ-Readiness/1.0",
    }

    try:
        async with httpx.AsyncClient(timeout=15, headers=headers) as client:
            user_resp = await client.get(f"{GITHUB_API}/users/{clean_user}")
            if user_resp.status_code != 200:
                logger.warning("GitHub API returned %s for %s", user_resp.status_code, clean_user)
                return {
                    "status": "NOT_FOUND",
                    "message": f"User '{clean_user}' not found on GitHub",
                    "summary": {"message": f"User '{clean_user}' not found on GitHub"},
                }
            user = user_resp.json()

            # Fetch recent owner repositories for project evidence
            repos_resp = await client.get(
                f"{GITHUB_API}/users/{clean_user}/repos",
                params={"sort": "updated", "per_page": 30, "type": "owner"},
            )
            repos = repos_resp.json() if repos_resp.status_code == 200 and isinstance(repos_resp.json(), list) else []

            # Analyze languages, activity, and project evidence
            languages = set()
            total_stars = 0
            recent_repos_summary = []

            now_dt = datetime.now(timezone.utc)
            recent_count = 0
            has_description_count = 0

            for r in repos:
                lang = r.get("language")
                if lang:
                    languages.add(lang)

                stars = r.get("stargazers_count", 0)
                total_stars += stars

                if r.get("description"):
                    has_description_count += 1

                # Count repos updated in the last 6 months
                updated = r.get("updated_at", "")
                try:
                    updated_dt = datetime.fromisoformat(updated.replace("Z", "+00:00"))
                    if (now_dt - updated_dt).days < 180:
                        recent_count += 1
                except (ValueError, TypeError):
                    pass

                if len(recent_repos_summary) < 5:
                    recent_repos_summary.append({
                        "name": r.get("name"),
                        "language": lang,
                        "stars": stars,
                        "description": (r.get("description") or "")[:120],
                        "updated_at": updated,
                    })

            # Calculate engineering practice signal
            repo_count_signal = min(1.0, len(repos) / 12)
            lang_diversity_signal = min(1.0, len(languages) / 4)
            recency_signal = min(1.0, recent_count / 6)
            doc_signal = min(1.0, has_description_count / 8)

            contributions_signal = round(
                (repo_count_signal * 0.25 + lang_diversity_signal * 0.25 + recency_signal * 0.30 + doc_signal * 0.20) * 100,
                1,
            )

            result = {
                "github_public_repos": len(repos) or user.get("public_repos", 0),
                "github_followers": user.get("followers", 0),
                "github_contributions_signal": contributions_signal,
                "sync_source": "OFFICIAL_API",
                "ownership_status": "SELF_DECLARED",
                "summary": {
                    "public_repos": len(repos) or user.get("public_repos", 0),
                    "languages": sorted(list(languages)),
                    "contributions_signal": contributions_signal,
                    "stars_count": total_stars,
                    "sync_source": "OFFICIAL_API",
                    "ownership_status": "SELF_DECLARED",
                },
                "raw_data": {
                    "recent_repos": recent_repos_summary,
                    "languages": sorted(list(languages)),
                },
            }

            _CACHE[cache_key] = (now, result)
            return result

    except Exception:
        logger.exception("GitHub fetch failed for %s", clean_user)
        return None


def compute_signal(profile: dict[str, Any] | None) -> dict[str, Any]:
    """Compute GitHub project evidence signal (0-100).

    Does NOT use followers as a major technical metric.
    """
    if not profile:
        return {"score": None, "status": "INCOMPLETE", "components": {}}

    repos = profile.get("github_public_repos") or 0
    contributions = profile.get("github_contributions_signal") or 0.0

    if repos == 0:
        return {"score": None, "status": "INCOMPLETE", "components": {}}

    score = min(100.0, round(contributions, 1))

    return {
        "score": score,
        "status": "AVAILABLE",
        "components": {
            "project_evidence": score,
            "public_repos": repos,
        },
    }
