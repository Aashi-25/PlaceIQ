"""
risk_scores.py — Risk score endpoints

Risk scores are computed by the ML model / rule engine (future).
For now these endpoints return dummy data so the frontend can render
risk badges and trend charts.
"""

from uuid import UUID, uuid4
from datetime import datetime

from fastapi import APIRouter, Depends, Query

from app.auth import get_current_user
from app.schemas.schemas import RiskScoreOut

router = APIRouter(prefix="/risk-scores", tags=["Risk Scores"])

# Dummy data for the frontend
DUMMY_SCORES = [
    RiskScoreOut(
        id=uuid4(), student_id=uuid4(), score=0.82, risk_level="high",
        factors='{"attendance": 0.4, "marks": 0.3, "fees": 0.12}',
        calculated_at=datetime.now(),
    ),
    RiskScoreOut(
        id=uuid4(), student_id=uuid4(), score=0.35, risk_level="medium",
        factors='{"attendance": 0.15, "marks": 0.2}',
        calculated_at=datetime.now(),
    ),
    RiskScoreOut(
        id=uuid4(), student_id=uuid4(), score=0.1, risk_level="low",
        factors='{"attendance": 0.05}',
        calculated_at=datetime.now(),
    ),
]


@router.get("/", response_model=list[RiskScoreOut])
async def list_risk_scores(
    risk_level: str | None = Query(None, description="Filter by: low / medium / high"),
    user: dict = Depends(get_current_user),
):
    """
    Get all risk scores, optionally filtered by risk level.

    TODO: Query DB with filters, support pagination.
    """
    if risk_level:
        return [s for s in DUMMY_SCORES if s.risk_level == risk_level]
    return DUMMY_SCORES


@router.get("/{student_id}", response_model=list[RiskScoreOut])
async def get_student_risk_scores(
    student_id: UUID,
    user: dict = Depends(get_current_user),
):
    """
    Get risk score history for a specific student (for trend charts).

    TODO: Query DB filtered by student_id, ordered by calculated_at.
    """
    return DUMMY_SCORES[:1]
