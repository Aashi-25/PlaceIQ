"""LeetCode public profile fetch, caching, and normalized signal.

Uses the public LeetCode GraphQL endpoint (https://leetcode.com/graphql).
Isolates all LeetCode-specific logic: if LeetCode changes, rate-limits,
or blocks requests (e.g. Cloudflare), the failure is caught gracefully
and returns None (status UNAVAILABLE), allowing the rest of PlaceIQ
to continue uninterrupted.

Includes:
- In-memory TTL caching (15 minutes)
- Clean summary payload for sync response
- Difficulty-weighted scoring (medium/hard > easy)
- Strictly no private credentials required (username only)
"""
import logging
import time
from typing import Any

import httpx

logger = logging.getLogger(__name__)

LEETCODE_GRAPHQL = "https://leetcode.com/graphql"
CACHE_TTL_SECONDS = 900  # 15 minutes

# In-memory cache: username -> (timestamp, data)
_CACHE: dict[str, tuple[float, dict[str, Any]]] = {}

LEETCODE_QUERY = """
query userPublicStats($username: String!) {
    matchedUser(username: $username) {
        submitStats {
            acSubmissionNum {
                difficulty
                count
            }
        }
        profile {
            ranking
            reputation
            userAvatar
        }
        badges {
            id
            displayName
            icon
        }
    }
    userContestRanking(username: $username) {
        rating
        attendedContestsCount
        globalRanking
        topPercentage
    }
}
"""


def clear_cache(username: str | None = None) -> None:
    """Clear cached profile for a username, or all if None."""
    if username:
        _CACHE.pop(username.lower(), None)
    else:
        _CACHE.clear()


async def fetch_profile(username: str, force_refresh: bool = False) -> dict[str, Any] | None:
    """Fetch LeetCode public profile via GraphQL with caching. Returns None on failure."""
    from app.services.platforms.url_parser import extract_platform_handle
    clean_user = extract_platform_handle("leetcode", username)
    if not clean_user:
        return None

    cache_key = clean_user.lower()
    now = time.time()

    if not force_refresh and cache_key in _CACHE:
        cached_time, cached_data = _CACHE[cache_key]
        if now - cached_time < CACHE_TTL_SECONDS:
            logger.info("Using cached LeetCode profile for %s", clean_user)
            return cached_data

    headers = {
        "Content-Type": "application/json",
        "Referer": f"https://leetcode.com/{clean_user}/",
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        ),
    }

    try:
        async with httpx.AsyncClient(timeout=15, headers=headers) as client:
            resp = await client.post(
                LEETCODE_GRAPHQL,
                json={"query": LEETCODE_QUERY, "variables": {"username": clean_user}},
            )
            if resp.status_code != 200:
                logger.warning("LeetCode GraphQL returned %s for %s", resp.status_code, clean_user)
                return None

            resp_json = resp.json()
            data = resp_json.get("data")
            if not data or not data.get("matchedUser"):
                errors = resp_json.get("errors") or []
                err_msg = errors[0].get("message") if errors and isinstance(errors[0], dict) else f"User '{clean_user}' does not exist on LeetCode"
                logger.warning("LeetCode user not found: %s (%s)", clean_user, err_msg)
                return {
                    "status": "NOT_FOUND",
                    "message": err_msg,
                    "summary": {"message": err_msg},
                }

            user_obj = data["matchedUser"]
            stats = user_obj.get("submitStats", {}).get("acSubmissionNum", [])
            diff_map = {s["difficulty"]: s["count"] for s in stats if isinstance(s, dict)}

            easy = diff_map.get("Easy", 0)
            medium = diff_map.get("Medium", 0)
            hard = diff_map.get("Hard", 0)
            total = diff_map.get("All", easy + medium + hard)

            contest_obj = data.get("userContestRanking") or {}
            rating = contest_obj.get("rating")
            if rating is not None:
                rating = round(float(rating), 1)

            contests = contest_obj.get("attendedContestsCount")
            badges = user_obj.get("badges") or []
            badge_names = [b.get("displayName") for b in badges if isinstance(b, dict) and b.get("displayName")]

            result = {
                "leetcode_total_solved": total,
                "leetcode_easy": easy,
                "leetcode_medium": medium,
                "leetcode_hard": hard,
                "leetcode_contest_rating": rating,
                "leetcode_contests": contests,
                "sync_source": "PUBLIC_GRAPHQL",
                "ownership_status": "SELF_DECLARED",
                "summary": {
                    "total_solved": total,
                    "easy": easy,
                    "medium": medium,
                    "hard": hard,
                    "contest_rating": rating,
                    "badges_count": len(badge_names),
                    "sync_source": "PUBLIC_GRAPHQL",
                    "ownership_status": "SELF_DECLARED",
                },
                "raw_data": {
                    "ranking": user_obj.get("profile", {}).get("ranking"),
                    "badges": badge_names[:5],
                    "contest_global_ranking": contest_obj.get("globalRanking"),
                },
            }

            _CACHE[cache_key] = (now, result)
            return result

    except Exception:
        logger.exception("LeetCode fetch failed for %s", clean_user)
        return None


def compute_signal(profile: dict[str, Any] | None) -> dict[str, Any]:
    """Compute a normalized LeetCode signal from fetched stats.

    Returns a dict with 'score' (0-100 or None) and component breakdown.
    Does NOT use total solved alone — weights difficulty and contest rating.
    """
    if not profile:
        return {"score": None, "status": "INCOMPLETE", "components": {}}

    easy = profile.get("leetcode_easy") or 0
    medium = profile.get("leetcode_medium") or 0
    hard = profile.get("leetcode_hard") or 0
    contest_rating = profile.get("leetcode_contest_rating")
    contests = profile.get("leetcode_contests") or 0

    if not easy and not medium and not hard and contest_rating is None:
        return {"score": None, "status": "INCOMPLETE", "components": {}}

    # Difficulty signal: medium and hard matter much more than easy
    # Caps for diminishing returns: easy 120, medium 220, hard 80
    difficulty_signal = min(1.0, (
        min(easy, 120) / 120 * 0.15 +
        min(medium, 220) / 220 * 0.50 +
        min(hard, 80) / 80 * 0.35
    ))

    # Contest signal: rating-based if participated
    contest_signal = 0.0
    if contest_rating and contest_rating > 0 and contests >= 3:
        # Rating 1400 → ~0.25, 1750 → ~0.65, 2100+ → ~1.0
        contest_signal = min(1.0, max(0.0, (contest_rating - 1200) / 850))
    elif contests and contests >= 1:
        contest_signal = 0.15  # Some participation

    # Activity signal: volume & consistency
    total = easy + medium + hard
    activity_signal = min(1.0, total / 180) * 0.6 + (0.4 if (contests and contests >= 5) else (contests or 0) * 0.08)
    activity_signal = min(1.0, activity_signal)

    score = round((difficulty_signal * 50 + contest_signal * 30 + activity_signal * 20), 1)
    score = min(100.0, score)

    return {
        "score": score,
        "status": "AVAILABLE",
        "components": {
            "difficulty_signal": round(difficulty_signal * 100, 1),
            "contest_signal": round(contest_signal * 100, 1),
            "activity_signal": round(activity_signal * 100, 1),
        },
    }
