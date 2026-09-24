"""Combined competitive coding signal from LeetCode, Codeforces, CodeChef.

Works gracefully when only one or two platforms are connected.
Does NOT treat raw platform numbers as direct proof of placement readiness.
"""
from typing import Any

from app.services.platforms import leetcode, codeforces, codechef, github


def competitive_coding_score(dev_profile: dict[str, Any] | None) -> dict[str, Any]:
    """Compute a combined competitive coding score from available platform data.

    The score gracefully works even when only one or two platforms are connected.
    Missing platforms are excluded from the average, not scored as zero.
    """
    if not dev_profile:
        return {"score": None, "status": "INCOMPLETE", "message": "No developer profile data",
                "platforms": {}}

    platforms = {}
    scores = []

    # LeetCode signal
    lc_data = {k: v for k, v in dev_profile.items() if k.startswith("leetcode_") and k != "leetcode_username"}
    if any(v is not None for v in lc_data.values()):
        lc_signal = leetcode.compute_signal(lc_data)
        platforms["leetcode"] = lc_signal
        if lc_signal["score"] is not None:
            scores.append(lc_signal["score"])

    # Codeforces signal
    cf_data = {k: v for k, v in dev_profile.items() if k.startswith("codeforces_") and k != "codeforces_handle"}
    if any(v is not None for v in cf_data.values()):
        cf_signal = codeforces.compute_signal(cf_data)
        platforms["codeforces"] = cf_signal
        if cf_signal["score"] is not None:
            scores.append(cf_signal["score"])

    # CodeChef signal
    cc_data = {k: v for k, v in dev_profile.items() if k.startswith("codechef_") and k != "codechef_username"}
    if any(v is not None for v in cc_data.values()):
        cc_signal = codechef.compute_signal(cc_data)
        platforms["codechef"] = cc_signal
        if cc_signal["score"] is not None:
            scores.append(cc_signal["score"])

    if not scores:
        return {"score": None, "status": "INCOMPLETE",
                "message": "No competitive coding data available",
                "platforms": platforms}

    combined = round(sum(scores) / len(scores), 1)
    return {
        "score": combined,
        "status": "AVAILABLE",
        "message": f"Based on {len(scores)} connected platform(s)",
        "platforms": platforms,
    }


def github_evidence_score(dev_profile: dict[str, Any] | None) -> dict[str, Any]:
    """Compute GitHub project evidence score."""
    if not dev_profile:
        return {"score": None, "status": "INCOMPLETE"}

    gh_data = {k: v for k, v in dev_profile.items() if k.startswith("github_") and k != "github_username"}
    if not any(v is not None for v in gh_data.values()):
        return {"score": None, "status": "INCOMPLETE"}

    return github.compute_signal(gh_data)


def profile_completion(dev_profile: dict[str, Any] | None) -> dict[str, Any]:
    """Compute profile completion percentage and list connected/missing platforms."""
    connected = []
    missing = []

    if not dev_profile:
        return {"percentage": 0, "connected": [], "missing": ["LeetCode", "Codeforces", "CodeChef", "GitHub"]}

    platform_checks = [
        ("LeetCode", "leetcode_username"),
        ("Codeforces", "codeforces_handle"),
        ("CodeChef", "codechef_username"),
        ("GitHub", "github_username"),
    ]

    for name, field in platform_checks:
        if dev_profile.get(field):
            connected.append(name)
        else:
            missing.append(name)

    total = len(platform_checks)
    pct = round(len(connected) / total * 100) if total else 0

    return {"percentage": pct, "connected": connected, "missing": missing}
