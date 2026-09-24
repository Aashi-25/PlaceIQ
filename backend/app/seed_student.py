"""Seed a test student account, linked profile, skill evidence, and company catalog.

Creates or updates:
1. Supabase Auth user: student@placeiq.edu / Student@PlaceIQ2026
2. Institutional Student record: Alex River (Roll No: 2026CSE001, CSE 2026, CGPA 8.4)
3. Profile record linking Supabase Auth ID with role STUDENT and student_id
4. Catalog of real companies across Product & Service tracks with varying criteria
5. Developer profile, project portfolio, internship, and CS fundamentals assessment
"""
import uuid
from datetime import datetime, date, timezone
from uuid import UUID

from app.auth import _supabase
from app.db import SessionLocal
from app.models.tables import Student
from app.models.placement import (
    Profile,
    Company,
    CompanyCriteria,
    StudentDeveloperProfile,
    StudentProject,
    StudentInternship,
    StudentSkillAssessment,
)
from app.services.ingestion import hash_roll, company_key

STUDENT_EMAIL = "student@placeiq.edu"
STUDENT_PASSWORD = "Student@PlaceIQ2026"
STUDENT_NAME = "Alex River"
ROLL_NO = "2026CSE001"


def seed():
    db = SessionLocal()
    try:
        print("1. Creating or locating Supabase Auth user...")
        # Check existing Supabase users
        existing_user = None
        try:
            users = _supabase.auth.admin.list_users()
            for u in users:
                if u.email.lower() == STUDENT_EMAIL.lower():
                    existing_user = u
                    break
        except Exception as e:
            print("Warning listing users:", e)

        if existing_user:
            user_id = UUID(existing_user.id)
            print(f"   Found existing Supabase user: {user_id}")
            # Ensure password is set to STUDENT_PASSWORD
            try:
                _supabase.auth.admin.update_user_by_id(
                    str(user_id),
                    {"password": STUDENT_PASSWORD, "email_confirm": True},
                )
                print("   Updated password for existing user")
            except Exception as e:
                print(f"   Note updating password: {e}")
        else:
            created = _supabase.auth.admin.create_user(
                {
                    "email": STUDENT_EMAIL,
                    "password": STUDENT_PASSWORD,
                    "email_confirm": True,
                }
            )
            user_id = UUID(created.user.id)
            print(f"   Created Supabase user: {user_id}")

        print("2. Creating or updating institutional student record...")
        hashed = hash_roll(ROLL_NO)
        student = db.query(Student).filter_by(hashed_roll_no=hashed).first()
        if not student:
            student = Student(
                id=uuid.uuid4(),
                hashed_roll_no=hashed,
                name=STUDENT_NAME,
                branch="CSE",
                batch=2026,
                cgpa=8.4,
                marks_10=85.0,
                marks_12=78.0,
                active_backlogs=0,
            )
            db.add(student)
            db.flush()
            print(f"   Created student {student.name} ({student.id})")
        else:
            student.name = STUDENT_NAME
            student.branch = "CSE"
            student.batch = 2026
            student.cgpa = 8.4
            student.marks_10 = 85.0
            student.marks_12 = 78.0
            student.active_backlogs = 0
            db.flush()
            print(f"   Updated student {student.name} ({student.id})")

        print("3. Linking PlaceIQ profile for user...")
        profile = db.get(Profile, user_id)
        if not profile:
            profile = Profile(
                id=user_id,
                email=STUDENT_EMAIL,
                role="STUDENT",
                student_id=student.id,
            )
            db.add(profile)
            print(f"   Created Profile for {STUDENT_EMAIL} -> STUDENT (linked to {student.id})")
        else:
            profile.role = "STUDENT"
            profile.student_id = student.id
            print(f"   Updated Profile for {STUDENT_EMAIL} -> STUDENT (linked to {student.id})")

        print("4. Seeding company criteria catalog...")
        companies_seed = [
            {
                "name": "Google",
                "role": "Software Engineer (L3)",
                "track": "PRODUCT",
                "criteria": {
                    "min_cgpa": 9.0,
                    "min_10th": 75.0,
                    "min_12th": 75.0,
                    "max_active_backlogs": 0,
                    "branches": ["CSE", "ECE", "IT"],
                    "batches": [2026],
                },
            },
            {
                "name": "Microsoft",
                "role": "Software Engineer",
                "track": "PRODUCT",
                "criteria": {
                    "min_cgpa": 8.0,
                    "min_10th": 70.0,
                    "min_12th": 70.0,
                    "max_active_backlogs": 0,
                    "branches": ["CSE", "ECE", "IT", "EE"],
                    "batches": [2026],
                },
            },
            {
                "name": "Amazon",
                "role": "SDE I",
                "track": "PRODUCT",
                "criteria": {
                    "min_cgpa": 7.5,
                    "min_10th": 65.0,
                    "min_12th": 65.0,
                    "max_active_backlogs": 0,
                    "branches": [],
                    "batches": [2026],
                },
            },
            {
                "name": "Oracle",
                "role": "Member of Technical Staff",
                "track": "PRODUCT",
                "criteria": {
                    "min_cgpa": 8.0,
                    "min_10th": 80.0,
                    "min_12th": 80.0,
                    "max_active_backlogs": 0,
                    "branches": ["CSE", "IT"],
                    "batches": [2026],
                },
            },
            {
                "name": "TCS Digital",
                "role": "Systems Engineer",
                "track": "SERVICE",
                "criteria": {
                    "min_cgpa": 7.0,
                    "min_10th": 60.0,
                    "min_12th": 60.0,
                    "max_active_backlogs": 0,
                    "branches": [],
                    "batches": [2026],
                },
            },
            {
                "name": "Infosys Specialist",
                "role": "Specialist Programmer",
                "track": "SERVICE",
                "criteria": {
                    "min_cgpa": 6.5,
                    "min_10th": 60.0,
                    "min_12th": 60.0,
                    "max_active_backlogs": 0,
                    "branches": [],
                    "batches": [2026],
                },
            },
        ]

        for item in companies_seed:
            existing = (
                db.query(Company)
                .filter_by(company_name=item["name"], role_name=item["role"])
                .first()
            )
            if not existing:
                comp = Company(
                    company_name=item["name"],
                    role_name=item["role"],
                    company_track=item["track"],
                    normalized_key=company_key(item["name"], item["role"]),
                )
                db.add(comp)
                db.flush()
                crit = CompanyCriteria(
                    company_id=comp.id,
                    **item["criteria"],
                )
                db.add(crit)
                print(f"   Created company: {item['name']} - {item['role']}")
            else:
                existing.company_track = item["track"]
                db.flush()
                crit = db.query(CompanyCriteria).filter_by(company_id=existing.id).first()
                if crit:
                    for k, v in item["criteria"].items():
                        setattr(crit, k, v)
                else:
                    db.add(CompanyCriteria(company_id=existing.id, **item["criteria"]))
                print(f"   Updated company: {item['name']} - {item['role']}")

        print("5. Seeding developer profile...")
        dev_profile = (
            db.query(StudentDeveloperProfile)
            .filter_by(student_id=student.id)
            .first()
        )
        if not dev_profile:
            dev_profile = StudentDeveloperProfile(
                student_id=student.id,
                leetcode_username="alex_river",
                leetcode_total_solved=380,
                leetcode_easy=120,
                leetcode_medium=210,
                leetcode_hard=50,
                leetcode_contest_rating=1820.0,
                leetcode_contests=18,
                codeforces_handle="alex_cf",
                codeforces_rating=1450,
                codeforces_max_rating=1480,
                codeforces_rank="specialist",
                codeforces_contests=8,
                github_username="alexriver",
                github_public_repos=16,
                github_followers=14,
                github_contributions_signal=72.0,
                portfolio_url="https://alexriver.dev",
                last_synced_at=datetime.now(timezone.utc),
            )
            db.add(dev_profile)
            print("   Created developer profile with synced stats")
        else:
            dev_profile.leetcode_username = "alex_river"
            dev_profile.leetcode_total_solved = 380
            dev_profile.leetcode_easy = 120
            dev_profile.leetcode_medium = 210
            dev_profile.leetcode_hard = 50
            dev_profile.leetcode_contest_rating = 1820.0
            dev_profile.leetcode_contests = 18
            dev_profile.codeforces_handle = "alex_cf"
            dev_profile.codeforces_rating = 1450
            dev_profile.codeforces_rank = "specialist"
            dev_profile.github_username = "alexriver"
            dev_profile.github_public_repos = 16
            dev_profile.github_contributions_signal = 72.0
            dev_profile.portfolio_url = "https://alexriver.dev"
            dev_profile.last_synced_at = datetime.now(timezone.utc)
            print("   Updated developer profile")

        print("6. Seeding project portfolio...")
        existing_proj = (
            db.query(StudentProject)
            .filter_by(student_id=student.id, title="PlaceIQ Placement Diagnostic Platform")
            .first()
        )
        if not existing_proj:
            db.add(
                StudentProject(
                    student_id=student.id,
                    title="PlaceIQ Placement Diagnostic Platform",
                    description="Full-stack predictive placement readiness and deterministic eligibility diagnosis system with LeetCode/GitHub skill evidence normalization.",
                    tech_stack=["React", "FastAPI", "PostgreSQL", "Tailwind CSS", "Framer Motion"],
                    project_type="FULL_STACK",
                    github_url="https://github.com/alexriver/placeiq",
                    live_url="https://placeiq-demo.vercel.app",
                    complexity_score=85.0,
                    verified=True,
                    verification_source="TPC_EVALUATION",
                )
            )
            print("   Created sample project")

        print("7. Seeding internship experience...")
        existing_intern = (
            db.query(StudentInternship)
            .filter_by(student_id=student.id, company_name="CloudScale Technologies")
            .first()
        )
        if not existing_intern:
            db.add(
                StudentInternship(
                    student_id=student.id,
                    company_name="CloudScale Technologies",
                    role="Backend Engineering Intern",
                    start_date=date(2025, 5, 1),
                    end_date=date(2025, 7, 31),
                    duration_months=3.0,
                    description="Developed asynchronous microservices, optimized query latency by 40% using PostgreSQL indexing, and implemented JWT role-based access control.",
                    tech_stack=["Python", "FastAPI", "PostgreSQL", "Docker", "Redis"],
                    verification_status="VERIFIED",
                )
            )
            print("   Created sample internship")

        print("8. Seeding skill assessment...")
        existing_assessment = (
            db.query(StudentSkillAssessment)
            .filter_by(student_id=student.id)
            .first()
        )
        if not existing_assessment:
            db.add(
                StudentSkillAssessment(
                    student_id=student.id,
                    dsa_score=82.0,
                    dbms_score=85.0,
                    os_score=78.0,
                    cn_score=76.0,
                    oop_score=84.0,
                    system_design_score=70.0,
                    aptitude_score=88.0,
                    reasoning_score=84.0,
                    assessment_source="CAMPUS_PRE_PLACEMENT_TEST",
                    assessed_at=datetime.now(timezone.utc),
                )
            )
            print("   Created skill assessment")

        db.commit()
        print("\nSUCCESS! Test student account and data seeded successfully.")
        print("--------------------------------------------------")
        print(f"Login URL:  http://localhost:5173/login")
        print(f"Email:      {STUDENT_EMAIL}")
        print(f"Password:   {STUDENT_PASSWORD}")
        print(f"Role:       STUDENT")
        print(f"Student:    {STUDENT_NAME} ({ROLL_NO})")
        print("--------------------------------------------------")

    except Exception as e:
        db.rollback()
        print("Error during seed:", e)
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed()
