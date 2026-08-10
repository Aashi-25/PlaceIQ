"""
auth.py — Supabase-based authentication for FastAPI

HOW AUTH WORKS (end-to-end):
────────────────────────────
1. The React frontend uses @supabase/supabase-js to sign the user in.
   Supabase returns a JWT (access_token) stored in the browser.

2. Every API call from React attaches that JWT via an Axios interceptor:
      Authorization: Bearer <access_token>

3. This file (auth.py) provides a FastAPI *dependency* called
   `get_current_user` that:
   a) Extracts the Bearer token from the request header
   b) Calls supabase.auth.get_user(token) using the Supabase Python
      client initialized with the SERVICE ROLE KEY
   c) If valid → returns user info (id, email, role)
      If invalid/expired → raises 401

WHY supabase.auth.get_user() instead of manual JWT decoding?
→ Supabase handles key rotation internally.  If we decoded JWTs manually
  with python-jose, we'd need to track the JWT secret and update it if
  Supabase rotates keys.  get_user() is one call and always correct.

ROLES:
→ We store the user's role ("teacher" or "admin") in Supabase's
  user_metadata.  When you create a user in Supabase, set:
      { "user_metadata": { "role": "teacher" } }
  The `require_role` wrapper restricts certain endpoints to admins.
"""

from functools import wraps
from typing import Any

from fastapi import Depends, HTTPException, Request, status
from supabase import create_client, Client

from app.config import settings

# ── Supabase server client (service role) ─────────────────
# The service-role key bypasses Row Level Security and can validate
# any user's token.  NEVER expose this key to the browser.
_supabase: Client = create_client(
    settings.SUPABASE_URL,
    settings.SUPABASE_SERVICE_KEY,
)


def _extract_token(request: Request) -> str:
    """
    Pull the Bearer token out of the Authorization header.
    Raises 401 if the header is missing or malformed.
    """
    auth_header: str | None = request.headers.get("Authorization")
    if not auth_header or not auth_header.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid Authorization header. Expected: Bearer <token>",
        )
    return auth_header.split(" ", 1)[1]


async def get_current_user(request: Request) -> dict[str, Any]:
    """
    FastAPI dependency — verifies the Supabase JWT and returns user info.

    Usage in a route:
        @router.get("/protected")
        async def protected(user: dict = Depends(get_current_user)):
            print(user["id"], user["email"], user["role"])

    Returns dict with keys: id, email, role
    """
    token = _extract_token(request)

    try:
        # This call hits Supabase's servers to validate the token.
        # It returns a UserResponse with a .user attribute.
        response = _supabase.auth.get_user(token)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Token verification failed: {exc}",
        )

    user = response.user
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
        )

    # Extract role from user_metadata (defaults to "teacher" if not set)
    role = (user.user_metadata or {}).get("role", "teacher")

    return {
        "id": str(user.id),
        "email": user.email,
        "role": role,
    }


def require_role(required_role: str):
    """
    Returns a FastAPI dependency that checks the user's role.

    Usage:
        @router.delete("/users/{id}", dependencies=[Depends(require_role("admin"))])
        async def delete_user(id: str):
            ...

    If the user's role doesn't match, raises 403 Forbidden.
    """
    async def role_checker(user: dict = Depends(get_current_user)):
        if user["role"] != required_role:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"This endpoint requires the '{required_role}' role. "
                       f"Your role: '{user['role']}'",
            )
        return user
    return role_checker
