"""
url_checker.py — Automated verification of live deployment URLs.

Checks whether student-provided live_url (Vercel, Netlify, Render, AWS, Heroku, etc.)
is live, reachable, SSL-secured, and responsive.
"""
from __future__ import annotations

import logging
import time
from urllib.parse import urlparse
import requests

logger = logging.getLogger(__name__)

DEFAULT_TIMEOUT = 5  # seconds
USER_AGENT = "PlaceIQ-Project-Verifier/1.0 (+https://placeiq.edu)"


def check_live_url(url: str | None, timeout: int = DEFAULT_TIMEOUT) -> dict:
    """
    Check if a project's deployed URL is reachable and responding.

    Returns:
        dict:
            - checked (bool): whether check was attempted
            - url (str | None): cleaned URL
            - is_live (bool): whether server returned a reachable HTTP code (200-399)
            - status_code (int | None): HTTP status code returned
            - response_time_ms (float | None): round-trip latency in ms
            - server (str | None): Server header (e.g., cloudflare, Vercel)
            - ssl_valid (bool): whether HTTPS handshake succeeded
            - reason (str): human-readable audit note
    """
    if not url or not url.strip():
        return {
            "checked": False,
            "url": None,
            "is_live": False,
            "status_code": None,
            "response_time_ms": None,
            "server": None,
            "ssl_valid": False,
            "reason": "No live deployment URL provided.",
        }

    cleaned_url = url.strip()
    if not cleaned_url.startswith(("http://", "https://")):
        cleaned_url = "https://" + cleaned_url

    parsed = urlparse(cleaned_url)
    if not parsed.netloc:
        return {
            "checked": True,
            "url": cleaned_url,
            "is_live": False,
            "status_code": None,
            "response_time_ms": None,
            "server": None,
            "ssl_valid": False,
            "reason": "Invalid URL structure.",
        }

    headers = {
        "User-Agent": USER_AGENT,
        "Accept": "text/html,application/xhtml+xml,application/json,*/*",
    }

    start_time = time.perf_counter()
    try:
        # First try a quick HEAD request to save bandwidth
        response = requests.head(
            cleaned_url,
            headers=headers,
            timeout=timeout,
            allow_redirects=True,
        )
        elapsed_ms = round((time.perf_counter() - start_time) * 1000, 1)

        # Some servers block HEAD or return 405 Method Not Allowed; fall back to GET
        if response.status_code in (405, 403, 501):
            start_time = time.perf_counter()
            response = requests.get(
                cleaned_url,
                headers=headers,
                timeout=timeout,
                allow_redirects=True,
                stream=True,  # don't download large body
            )
            elapsed_ms = round((time.perf_counter() - start_time) * 1000, 1)

        code = response.status_code
        server = response.headers.get("Server")
        is_live = (200 <= code < 400)
        ssl_valid = cleaned_url.startswith("https://")

        if is_live:
            reason = f"Deployment active and responsive (HTTP {code}, {elapsed_ms}ms)."
        else:
            reason = f"Deployment returned HTTP {code}."

        return {
            "checked": True,
            "url": cleaned_url,
            "is_live": is_live,
            "status_code": code,
            "response_time_ms": elapsed_ms,
            "server": server,
            "ssl_valid": ssl_valid,
            "reason": reason,
        }

    except requests.exceptions.SSLError as e:
        logger.info("SSL error checking %s: %s", cleaned_url, e)
        return {
            "checked": True,
            "url": cleaned_url,
            "is_live": False,
            "status_code": None,
            "response_time_ms": None,
            "server": None,
            "ssl_valid": False,
            "reason": "SSL certificate verification failed.",
        }
    except requests.exceptions.Timeout:
        logger.info("Timeout checking %s after %ds", cleaned_url, timeout)
        return {
            "checked": True,
            "url": cleaned_url,
            "is_live": False,
            "status_code": None,
            "response_time_ms": None,
            "server": None,
            "ssl_valid": cleaned_url.startswith("https://"),
            "reason": f"Connection timed out after {timeout} seconds.",
        }
    except requests.exceptions.ConnectionError:
        logger.info("Connection error for %s", cleaned_url)
        return {
            "checked": True,
            "url": cleaned_url,
            "is_live": False,
            "status_code": None,
            "response_time_ms": None,
            "server": None,
            "ssl_valid": False,
            "reason": "Host unreachable or DNS lookup failed.",
        }
    except Exception as e:
        logger.warning("Unexpected error checking URL %s: %s", cleaned_url, e)
        return {
            "checked": True,
            "url": cleaned_url,
            "is_live": False,
            "status_code": None,
            "response_time_ms": None,
            "server": None,
            "ssl_valid": False,
            "reason": f"Verification error: {str(e)}",
        }
