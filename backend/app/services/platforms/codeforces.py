"""Codeforces public profile fetch, caching, and normalized signal.

Uses the official Codeforces API (https://codeforces.com/api):
- user.info: profile details, current/max rating, current/max rank
- user.rating: rated contest history and participation
- user.status: recent submissions and derivable unique solved problems

Includes:
- Polite rate-limiting between consecutive requests
- In-memory TTL caching (15 minutes) to prevent redundant API calls
- Graceful error handling (PlaceIQ continues working if Codeforces is unreachable)
- Strictly no private credentials required (handle only)
"""
import asyncio
import logging
import time
from typing import Any

import httpx

logger = logging.getLogger(__name__)

CF_API = "https://codeforces.com/api"
HEADERS = {"User-Agent": "PlaceIQ-Readiness-Engine/1.0 (Education; Placement Analytics)"}
CACHE_TTL_SECONDS = 900  # 15 minutes

# In-memory cache: handle -> (timestamp, data)
_CACHE: dict[str, tuple[float, dict[str, Any]]] = {}


def clear_cache(handle: str | None = None) -> None:
    """Clear cached profile for a handle, or all handles if None."""
    if handle:
        _CACHE.pop(handle.lower(), None)
    else:
        _CACHE.clear()


async def fetch_profile(handle: str, force_refresh: bool = False) -> dict[str, Any] | None:
    """Fetch Codeforces public profile for a handle with caching and rate-limiting.

    Returns None on failure or user-not-found.
    """
    from app.services.platforms.url_parser import extract_platform_handle
    clean_handle = extract_platform_handle("codeforces", handle)
    if not clean_handle:
        return None

    cache_key = clean_handle.lower()
    now = time.time()

    # Check cache
    if not force_refresh and cache_key in _CACHE:
        cached_time, cached_data = _CACHE[cache_key]
        if now - cached_time < CACHE_TTL_SECONDS:
            logger.info("Using cached Codeforces profile for %s", clean_handle)
            return cached_data

    try:
        async with httpx.AsyncClient(timeout=15, headers=HEADERS) as client:
            # 1. user.info
            info_resp = await client.get(f"{CF_API}/user.info", params={"handles": clean_handle})
            if info_resp.status_code != 200:
                logger.warning("Codeforces user.info returned %s for %s", info_resp.status_code, clean_handle)
                return {
                    "status": "NOT_FOUND",
                    "message": f"Handle '{clean_handle}' not found on Codeforces",
                    "summary": {"message": f"Handle '{clean_handle}' not found on Codeforces"},
                }
            info_json = info_resp.json()
            if info_json.get("status") != "OK" or not info_json.get("result"):
                return {
                    "status": "NOT_FOUND",
                    "message": f"Handle '{clean_handle}' not found on Codeforces",
                    "summary": {"message": f"Handle '{clean_handle}' not found on Codeforces"},
                }
            user = info_json["result"][0]

            # Polite spacing between requests to respect rate limit
            await asyncio.sleep(0.3)

            # 2. user.rating (contest history)
            contests = 0
            rating_history = []
            try:
                rating_resp = await client.get(f"{CF_API}/user.rating", params={"handle": clean_handle})
                if rating_resp.status_code == 200:
                    rating_json = rating_resp.json()
                    if rating_json.get("status") == "OK":
                        rating_history = rating_json.get("result", [])
                        contests = len(rating_history)
            except Exception as e:
                logger.warning("Codeforces user.rating failed for %s: %s", clean_handle, e)

            await asyncio.sleep(0.3)

            # 3. user.status (submissions — derivable solved problems count)
            solved_problems: set[str] = set()
            recent_subs = []
            try:
                # Fetch up to 100 recent submissions to derive solved count & activity
                status_resp = await client.get(
                    f"{CF_API}/user.status",
                    params={"handle": clean_handle, "from": 1, "count": 100},
                )
                if status_resp.status_code == 200:
                    status_json = status_resp.json()
                    if status_json.get("status") == "OK":
                        for sub in status_json.get("result", []):
                            prob = sub.get("problem", {})
                            c_id = prob.get("contestId")
                            idx = prob.get("index")
                            if sub.get("verdict") == "OK" and c_id and idx:
                                solved_problems.add(f"{c_id}-{idx}")
                            if len(recent_subs) < 5:
                                recent_subs.append({
                                    "id": sub.get("id"),
                                    "problem_name": prob.get("name"),
                                    "verdict": sub.get("verdict"),
                                    "rating": prob.get("rating"),
                                    "programming_language": sub.get("programmingLanguage"),
                                    "creation_time_seconds": sub.get("creationTimeSeconds"),
                                })
            except Exception as e:
                logger.warning("Codeforces user.status failed for %s: %s", clean_handle, e)

            result = {
                "codeforces_rating": user.get("rating"),
                "codeforces_max_rating": user.get("maxRating"),
                "codeforces_rank": user.get("rank"),
                "codeforces_max_rank": user.get("maxRank"),
                "codeforces_contests": contests,
                "codeforces_recent_unique_solved": len(solved_problems),
                "codeforces_solved_count": len(solved_problems),  # Backward compatibility
                "sync_source": "OFFICIAL_API",
                "ownership_status": "SELF_DECLARED",
                # Clean summary payload for sync response
                "summary": {
                    "rating": user.get("rating"),
                    "max_rating": user.get("maxRating"),
                    "rank": user.get("rank"),
                    "rated_contests": contests,
                    "recent_unique_solved": len(solved_problems),
                    "solved_count": len(solved_problems),
                    "note": f"{len(solved_problems)} solved in recent 100 submissions",
                    "sync_source": "OFFICIAL_API",
                    "ownership_status": "SELF_DECLARED",
                },
                "raw_data": {
                    "user": user,
                    "recent_submissions": recent_subs,
                    "contests_participated": contests,
                },
            }

            # Cache the result
            _CACHE[cache_key] = (now, result)
            return result

    except Exception:
        logger.exception("Codeforces fetch failed for %s", clean_handle)
        return None


def compute_signal(profile: dict[str, Any] | None) -> dict[str, Any]:
    """Compute a normalized Codeforces competitive coding signal (0-100).

    Rating bands:
    - Newbie: < 1200
    - Pupil: 1200-1399
    - Specialist: 1400-1599
    - Expert: 1600-1899
    - Candidate Master: 1900-2099
    - Master: 2100+
    """
    if not profile:
        return {"score": None, "status": "INCOMPLETE", "components": {}}

    max_rating = profile.get("codeforces_max_rating")
    current_rating = profile.get("codeforces_rating")
    contests = profile.get("codeforces_contests") or 0
    solved = profile.get("codeforces_solved_count") or 0

    if max_rating is None and current_rating is None:
        return {"score": None, "status": "INCOMPLETE", "components": {}}

    rating = max_rating or current_rating or 0

    # Rating signal: 800 → ~0.06, 1200 → ~0.31, 1600 → ~0.56, 2000 → ~0.81, 2300+ → ~1.0
    rating_signal = min(1.0, max(0.0, (rating - 700) / 1600))

    # Contest participation signal: minimum 5 contests for meaningful data
    if contests >= 15:
        participation_signal = 1.0
    elif contests >= 5:
        participation_signal = 0.6 + (contests - 5) * 0.04
    elif contests >= 1:
        participation_signal = contests * 0.12
    else:
        participation_signal = 0.0

    # Solved problems bonus (capped at 50 problems from status window)
    solved_signal = min(1.0, solved / 50)

    score = round(rating_signal * 65 + participation_signal * 25 + solved_signal * 10, 1)
    score = min(100.0, score)

    return {
        "score": score,
        "status": "AVAILABLE",
        "components": {
            "rating_signal": round(rating_signal * 100, 1),
            "participation_signal": round(participation_signal * 100, 1),
            "solved_signal": round(solved_signal * 100, 1),
        },
    }
