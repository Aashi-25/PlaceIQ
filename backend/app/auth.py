"""Verify Supabase sessions and authorize using server-managed profiles.

Editable Supabase user metadata is never used for role decisions.
"""

import hashlib
import time
from typing import Any

from fastapi import Depends, HTTPException, Request, status
from supabase import create_client, Client

from app.config import settings
from app.db import get_db
from app.models.placement import Profile
from sqlalchemy.orm import Session
from uuid import UUID

_AUTH_CACHE: dict[str, tuple[float, dict[str, Any]]] = {}
_AUTH_CACHE_TTL = 30.0
_AUTH_CACHE_MAX = 512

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


async def get_current_user(request: Request, db: Session = Depends(get_db)) -> dict[str, Any]:
    """
    FastAPI dependency — verifies the Supabase JWT and returns user info.

    Usage in a route:
        @router.get("/protected")
        async def protected(user: dict = Depends(get_current_user)):
            print(user["id"], user["email"], user["role"])

    Returns dict with keys: id, email, role
    """
    token = _extract_token(request)
    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    now = time.monotonic()
    cached = _AUTH_CACHE.get(token_hash)
    if cached is not None:
        expires_at, cached_user = cached
        if now < expires_at:
            return cached_user
        _AUTH_CACHE.pop(token_hash, None)

    try:
        # This call hits Supabase's servers to validate the token.
        # It returns a UserResponse with a .user attribute.
        response = _supabase.auth.get_user(token)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired session",
        )

    user = response.user
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
        )

    # Resolve role from the protected application profile.
    profile = db.get(Profile, UUID(str(user.id)))
    if profile is None:
        raise HTTPException(status_code=403, detail="Account has no PlaceIQ profile. Contact your administrator.")
    role = profile.role

    result = {
        "id": str(user.id),
        "email": user.email,
        "role": role,
        "student_id": str(profile.student_id) if profile.student_id else None,
    }
    if len(_AUTH_CACHE) >= _AUTH_CACHE_MAX:
        _AUTH_CACHE.clear()
    _AUTH_CACHE[token_hash] = (now + _AUTH_CACHE_TTL, result)
    return result


def require_role(*required_roles: str):
    """
    Returns a FastAPI dependency that checks the user's role.

    Usage:
        @router.delete("/users/{id}", dependencies=[Depends(require_role("admin"))])
        async def delete_user(id: str):
            ...

    If the user's role doesn't match, raises 403 Forbidden.
    """
    async def role_checker(user: dict = Depends(get_current_user)):
        if user["role"] not in required_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Your role cannot access this resource",
            )
        return user
    return role_checker
