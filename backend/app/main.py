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

from app.auth import require_role
from fastapi import Depends
from app.routers import placement, student
import app.models.placement
import app.models.tables  # noqa: F401

from app.routers import (
    auth_router,
    students,
    attendance,
    marks,
    fees,
    risk_scores,
    interventions,
    alerts,
    validation,
)

# Schema updates are explicit: python -m app.migrate.

# ── App setup ─────────────────────────────────────────────
app = FastAPI(
    title="PlaceIQ API",
    description="Placement Prediction & Readiness System",
    version="0.1.0",
)

# ── CORS ──────────────────────────────────────────────────
# WHY: The React app runs on localhost:5173 (Vite default).
# Without CORS, the browser blocks cross-origin requests from
# the frontend to this API on localhost:8000.
#
# In production, replace "*" origins with your actual domain.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",   # Vite dev server
        "http://localhost:3000",   # fallback if port changes
    ],
    allow_credentials=True,        # allow cookies/auth headers
    allow_methods=["*"],           # allow all HTTP methods
    allow_headers=["*"],           # allow all headers (including Authorization)
)

# ── Register routers ─────────────────────────────────────
# Each router is defined in app/routers/ and handles a group of endpoints.
# The prefix in each router file (e.g. "/students") becomes the URL path.
app.include_router(auth_router.router)
app.include_router(placement.router)
app.include_router(student.router)
# Legacy data remains available only to administrators; new clients use /api.
for legacy in (students, attendance, marks, fees, risk_scores, interventions, alerts, validation):
    app.include_router(legacy.router, dependencies=[Depends(require_role("ADMIN"))], include_in_schema=False)


# ── Health check ──────────────────────────────────────────
@app.get("/", tags=["Health"])
async def root():
    """Quick health check — hit this to confirm the API is running."""
    return {"status": "ok", "message": "PlaceIQ API is running"}
