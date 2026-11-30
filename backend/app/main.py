"""
main.py — FastAPI application entry point

Run with:  uvicorn app.main:app --reload
Swagger UI: http://localhost:8000/docs

This file does three things:
  1. Creates the FastAPI app with metadata
  2. Configures CORS so the React dev server (localhost:5173) can call the API
  3. Includes all routers with their URL prefixes
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.routers import auth_router, placement, student, chatbot
import app.models.placement
import app.models.tables  # noqa: F401

# Schema updates are explicit: python -m app.migrate.
# ── App setup ─────────────────────────────────────────────
app = FastAPI(
    title="PlaceIQ API",
    description="Placement Prediction & Readiness System",
    version="0.2.0",
)

# ── CORS (Environment-Driven) ─────────────────────────────
allowed_origins = [origin.strip() for origin in settings.ALLOWED_ORIGINS.split(",") if origin.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Register active PlaceIQ routers ───────────────────────
app.include_router(auth_router.router)
app.include_router(placement.router)
app.include_router(student.router)
app.include_router(chatbot.router)

# Administrative student management (restricted strictly to ADMIN)
from app.auth import require_role
from fastapi import Depends
from app.routers import students
app.include_router(students.router, dependencies=[Depends(require_role("ADMIN"))], include_in_schema=False)


# ── Health check ──────────────────────────────────────────
@app.get("/", tags=["Health"])
async def root():
    """Quick health check — hit this to confirm the API is running."""
    return {"status": "ok", "message": "PlaceIQ API is running"}
