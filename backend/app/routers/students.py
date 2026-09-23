"""
students.py — CRUD endpoints for the students table
"""

from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.db import get_db
from app.models.tables import Student
from app.schemas.schemas import StudentCreate, StudentUpdate, StudentOut

router = APIRouter(prefix="/students", tags=["Students"])


@router.get("/", response_model=list[StudentOut])
async def list_students(
    risk_level: str | None = Query(None, description="Filter by: low / medium / high"),
    department: str | None = Query(None),
    db: Session = Depends(get_db),
):
    """List all students from database."""
    query = db.query(Student)
    if risk_level:
        query = query.filter(Student.risk_level == risk_level)
    if department:
        query = query.filter(Student.department == department)
    return query.order_by(Student.created_at.desc()).all()


@router.get("/{student_id}", response_model=StudentOut)
async def get_student(student_id: UUID, db: Session = Depends(get_db)):
    """Get a single student by ID."""
    student = db.query(Student).filter(Student.id == student_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")
    return student


@router.post("/", response_model=StudentOut, status_code=201)
async def create_student(student: StudentCreate, db: Session = Depends(get_db)):
    """Create a new student record."""
    db_student = Student(
        name=student.name,
        enrollment_no=student.enrollment_no,
        email=student.email,
        department=student.department or "General",
        semester=student.semester or 1,
        risk_level="low",
    )
    db.add(db_student)
    db.commit()
    db.refresh(db_student)
    return db_student


@router.put("/{student_id}", response_model=StudentOut)
async def update_student(student_id: UUID, updates: StudentUpdate, db: Session = Depends(get_db)):
    """Update a student's info."""
    student = db.query(Student).filter(Student.id == student_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")

    update_data = updates.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(student, key, value)

    db.commit()
    db.refresh(student)
    return student


@router.delete("/{student_id}", status_code=204)
async def delete_student(student_id: UUID, db: Session = Depends(get_db)):
    """Delete a student record."""
    student = db.query(Student).filter(Student.id == student_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")
    db.delete(student)
    db.commit()
    return None
