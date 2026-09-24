"""Smart URL and handle extractor for developer platforms.

Handles:
- Raw handles: 'tourist', 'neal_wu', 'torvalds'
- Profile URLs: 'https://codeforces.com/profile/tourist', 'https://leetcode.com/u/neal_wu/'
- Handle prefixes: '@torvalds'
"""
import re


def extract_platform_handle(platform: str, raw_input: str | None) -> str | None:
    """Extract clean handle/username from raw handle or full profile URL."""
    if not raw_input:
        return None
    cleaned = raw_input.strip()
    if not cleaned:
        return None

    # Strip URL query params & hash and trailing slashes
    cleaned = cleaned.split("?")[0].split("#")[0].rstrip("/")

    # Codeforces: e.g. https://codeforces.com/profile/{handle}
    if "codeforces.com" in cleaned:
        match = re.search(r"codeforces\.com/(?:profile/)?([^/?#]+)", cleaned, re.IGNORECASE)
        if match:
            return match.group(1).strip()

    # LeetCode: e.g. https://leetcode.com/u/{username} or /username
    if "leetcode.com" in cleaned:
        match = re.search(r"leetcode\.com/(?:u/)?([^/?#]+)", cleaned, re.IGNORECASE)
        if match:
            return match.group(1).strip()

    # CodeChef: e.g. https://www.codechef.com/users/{username}
    if "codechef.com" in cleaned:
        match = re.search(r"codechef\.com/(?:users/)?([^/?#]+)", cleaned, re.IGNORECASE)
        if match:
            return match.group(1).strip()

    # GitHub: e.g. https://github.com/{username}
    if "github.com" in cleaned:
        match = re.search(r"github\.com/([^/?#]+)", cleaned, re.IGNORECASE)
        if match:
            return match.group(1).strip()

    # If it's a general URL (contains slash), take the last path segment
    if "/" in cleaned:
        return cleaned.split("/")[-1].lstrip("@").strip()

    # Otherwise strip leading @
    return cleaned.lstrip("@").strip()
