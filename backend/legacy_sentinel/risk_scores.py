"""
risk_scores.py — Risk score calculation & list endpoints
"""

from uuid import UUID
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db import get_db
from app.models.tables import RiskScore
from app.schemas.schemas import RiskScoreOut, MessageResponse
from app.services.risk_engine import calculate_all_risks, calculate_risk

router = APIRouter(prefix="/risk-scores", tags=["Risk Scores"])


@router.post("/recalculate", response_model=MessageResponse)
async def batch_recalculate_risk_scores(db: Session = Depends(get_db)):
    """Triggers batch risk score calculation for all students in the database."""
    count = calculate_all_risks(db)
    return MessageResponse(
        message=f"Recalculated risk scores for {count} students using rule-based risk engine.",
        count=count,
    )


@router.get("/", response_model=list[RiskScoreOut])
async def list_risk_scores(
    risk_level: str | None = Query(None, description="Filter by: low / medium / high"),
    db: Session = Depends(get_db),
):
    query = db.query(RiskScore)
    if risk_level:
        query = query.filter(RiskScore.risk_level == risk_level)
    return query.order_by(RiskScore.calculated_at.desc()).all()


@router.get("/{student_id}", response_model=list[RiskScoreOut])
async def get_student_risk_scores(
    student_id: UUID,
    db: Session = Depends(get_db),
):
    # Recalculate or query history
    query = (
        db.query(RiskScore)
        .filter(RiskScore.student_id == student_id)
        .order_by(RiskScore.calculated_at.desc())
    )
    results = query.all()
    if not results:
        try:
            latest = calculate_risk(student_id, db)
            return [latest]
        except Exception:
            return []
    return results
