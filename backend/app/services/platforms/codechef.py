"""CodeChef public profile fetch, fallback handling, caching, and signal.

CodeChef does not provide an official REST API like Codeforces.
This module uses a multi-tier approach:
1. Public community API proxy (https://codechef-api.vercel.app/handle/)
2. Graceful fallback: if unavailable, returns None (status UNAVAILABLE)

IMPORTANT: Product Readiness and PlaceIQ core functions do NOT depend
on CodeChef being reachable. If CodeChef fails, sync continues seamlessly.

Includes:
- In-memory TTL caching (15 minutes)
- Clean summary payload for sync response
- Strictly no private credentials required (username only)
"""
import logging
import re
import time
from typing import Any

import httpx

logger = logging.getLogger(__name__)

CODECHEF_API = "https://codechef-api.vercel.app/handle"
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
    """Fetch CodeChef public profile stats. Returns None on failure."""
    from app.services.platforms.url_parser import extract_platform_handle
    clean_user = extract_platform_handle("codechef", username)
    if not clean_user:
        return None

    cache_key = clean_user.lower()
    now = time.time()

    if not force_refresh and cache_key in _CACHE:
        cached_time, cached_data = _CACHE[cache_key]
        if now - cached_time < CACHE_TTL_SECONDS:
            logger.info("Using cached CodeChef profile for %s", clean_user)
            return cached_data

    # Tier 1: Community API wrapper
    headers = {"User-Agent": "PlaceIQ-Readiness/1.0"}
    try:
        async with httpx.AsyncClient(timeout=12, headers=headers) as client:
            resp = await client.get(f"{CODECHEF_API}/{clean_user}")
            if resp.status_code == 200:
                data = resp.json()
                if data and data.get("success") is not False:
                    rating = _safe_int(data.get("currentRating"))
                    highest = _safe_int(data.get("highestRating"))
                    stars = data.get("stars")
                    rating_data = data.get("ratingData")
                    contests = _safe_int(rating_data.get("contestsGiven")) if isinstance(rating_data, dict) else None

                    result = {
                        "codechef_rating": rating,
                        "codechef_highest_rating": highest,
                        "codechef_stars": stars,
                        "codechef_contests": contests,
                        "sync_source": "COMMUNITY_API",
                        "ownership_status": "SELF_DECLARED",
                        "summary": {
                            "rating": rating,
                            "highest_rating": highest,
                            "stars": stars,
                            "contests": contests,
                            "sync_source": "COMMUNITY_API",
                            "ownership_status": "SELF_DECLARED",
                        },
                        "raw_data": {
                            "global_rank": data.get("globalRank"),
                            "country_rank": data.get("countryRank"),
                        },
                    }
                    _CACHE[cache_key] = (now, result)
                    return result
    except Exception as e:
        logger.debug("CodeChef community API failed for %s: %s", clean_user, e)

    # Tier 2: Public profile page regex fallback
    try:
        async with httpx.AsyncClient(
            timeout=10,
            headers={
                "User-Agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
                ),
            },
        ) as client:
            resp = await client.get(f"https://www.codechef.com/users/{clean_user}")
            if resp.status_code == 200:
                html = resp.text
                rating_match = re.search(r'class="rating-number"[^>]*>\s*(\d+)\s*<', html)
                highest_match = re.search(r'Highest Rating[^\d]*(\d+)', html)

                # Count stars from rating-star container
                star_section = re.search(r'class="rating-star"[^>]*>(.*?)</div>', html, re.DOTALL)
                star_count = len(re.findall(r'&#9733;', star_section.group(1))) if star_section else 1
                stars = f"{star_count}★" if star_count else "1★"

                # Extract contest count from Drupal settings JSON
                contest_history = re.findall(r'"date_versus_rating":\{.*?"all":\[(.*?)\],"all_old"', html, re.DOTALL)
                contests_count = None
                if contest_history:
                    ratings = re.findall(r'"rating":"(\d+)"', contest_history[0])
                    contests_count = len(ratings)

                rating = int(rating_match.group(1)) if rating_match else None
                highest = int(highest_match.group(1)) if highest_match else (rating or 0)

                if rating is not None:
                    result = {
                        "codechef_rating": rating,
                        "codechef_highest_rating": highest,
                        "codechef_stars": stars,
                        "codechef_contests": contests_count,
                        "sync_source": "HTML_FALLBACK",
                        "ownership_status": "SELF_DECLARED",
                        "summary": {
                            "rating": rating,
                            "highest_rating": highest,
                            "stars": stars,
                            "contests": contests_count,
                            "sync_source": "HTML_FALLBACK",
                            "ownership_status": "SELF_DECLARED",
                        },
                        "raw_data": {"source": "direct_profile_html"},
                    }
                    _CACHE[cache_key] = (now, result)
                    return result
    except Exception:
        logger.debug("CodeChef fallback HTML scrape failed for %s", clean_user)

    logger.warning("CodeChef profile fetch unavailable for %s", clean_user)
    return None


def _safe_int(value) -> int | None:
    if value is None:
        return None
    try:
        return int(value)
    except (ValueError, TypeError):
        return None


def compute_signal(profile: dict[str, Any] | None) -> dict[str, Any]:
    """Compute a normalized CodeChef competitive coding signal (0-100)."""
    if not profile:
        return {"score": None, "status": "INCOMPLETE", "components": {}}

    highest = profile.get("codechef_highest_rating")
    current = profile.get("codechef_rating")
    contests = profile.get("codechef_contests") or 0

    if highest is None and current is None:
        return {"score": None, "status": "INCOMPLETE", "components": {}}

    rating = highest or current or 0

    # Rating signal: 1000 → ~0.0, 1400 (2★) → ~0.28, 1750 (3★) → ~0.53, 2050 (5★) → ~0.75, 2300+ → ~1.0
    rating_signal = min(1.0, max(0.0, (rating - 1000) / 1400))

    # Participation signal
    if contests >= 15:
        participation_signal = 1.0
    elif contests >= 5:
        participation_signal = 0.5 + (contests - 5) * 0.05
    elif contests >= 1:
        participation_signal = contests * 0.1
    else:
        participation_signal = 0.3  # Some baseline if rating exists without contest count

    score = round(rating_signal * 75 + participation_signal * 25, 1)
    score = min(100.0, score)

    return {
        "score": score,
        "status": "AVAILABLE",
        "components": {
            "rating_signal": round(rating_signal * 100, 1),
            "participation_signal": round(participation_signal * 100, 1),
        },
    }
