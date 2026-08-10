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

from app.routers import (
    auth_router,
    students,
    attendance,
    marks,
    fees,
    risk_scores,
    interventions,
    alerts,
)

# ── App setup ─────────────────────────────────────────────
app = FastAPI(
    title="Sentinel API",
    description="Student risk intelligence API — decision-support for identifying and supporting at-risk students.",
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
app.include_router(students.router)
app.include_router(attendance.router)
app.include_router(marks.router)
app.include_router(fees.router)
app.include_router(risk_scores.router)
app.include_router(interventions.router)
app.include_router(alerts.router)


# ── Health check ──────────────────────────────────────────
@app.get("/", tags=["Health"])
async def root():
    """Quick health check — hit this to confirm the API is running."""
    return {"status": "ok", "message": "Sentinel API is running"}
