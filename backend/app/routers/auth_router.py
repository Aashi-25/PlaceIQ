"""
auth_router.py — Authentication endpoints

These endpoints are thin wrappers around Supabase Auth.
The React frontend already handles sign-in via @supabase/supabase-js,
so POST /auth/login is here mainly if you want server-side login too
(e.g. for testing via Swagger UI).

GET /auth/me is the primary endpoint the frontend calls to verify
"am I still logged in?" and get the current user's role.
"""

from fastapi import APIRouter, Depends

from app.auth import get_current_user
from app.schemas.schemas import LoginRequest, UserOut

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/login")
async def login(credentials: LoginRequest):
    """
    Server-side login via Supabase (optional — the React app typically
    handles login client-side).

    TODO: Use supabase.auth.sign_in_with_password(credentials) here
    and return the session tokens.
    """
    # TODO: Implement server-side login
    return {
        "message": "Login endpoint stub — implement with supabase.auth.sign_in_with_password()",
        "email": credentials.email,
    }


@router.get("/me", response_model=UserOut)
async def get_me(user: dict = Depends(get_current_user)):
    """
    Returns the currently authenticated user's info.
    The frontend calls this on app load to check auth state and get role.

    This works because get_current_user (from auth.py) already verified
    the JWT and extracted user info — we just return it.
    """
    return UserOut(id=user["id"], email=user["email"], role=user["role"])
