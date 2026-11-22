"""Master seeding script: provisions all 3 credentials, company criteria,
Gagan's student profile & developer evidence, cohort data, and trained OA model.
"""
import uuid
from datetime import datetime, date, timezone
from uuid import UUID

from app.auth import _supabase
from app.db import SessionLocal
from app.models.tables import Student, Intervention
from app.models.placement import (
    Profile,
    Company,
    CompanyCriteria,
    CompanyVisit,
    RecruitmentRoundResult,
    StudentDeveloperProfile,
    StudentProject,
    StudentInternship,
    StudentSkillAssessment,
)
from app.services.ingestion import hash_roll, company_key


ACCOUNTS = [
    {
        "email": "admin@placeiq.edu",
        "password": "Password123!",
        "role": "ADMIN",
        "is_student": False,
    },
    {
        "email": "tpc@placeiq.edu",
        "password": "Password123!",
        "role": "TPC_COORDINATOR",
        "is_student": False,
    },
    {
        "email": "gagan@placeiq.edu",
        "password": "PlaceIQ!bkQSxF3GkcexwGdI9a",
        "role": "STUDENT",
        "is_student": True,
        "name": "Gagan Sharma",
        "roll_no": "2026CSE042",
        "branch": "CSE",
        "batch": 2026,
        "cgpa": 8.2,
        "marks_10": 85.0,
        "marks_12": 58.0,  # 58% cleanly triggers 12th board lockout for 60% companies
        "active_backlogs": 0,
    },
]


def ensure_supabase_user(email: str, password: str) -> UUID:
    """Find or create Supabase Auth user and set password."""
    try:
        users = _supabase.auth.admin.list_users()
        for u in users:
            if u.email.lower() == email.lower():
                user_id = UUID(str(u.id))
                try:
                    _supabase.auth.admin.update_user_by_id(
                        str(user_id),
                        {"password": password, "email_confirm": True},
                    )
                except Exception as e:
                    print(f"   Note updating password for {email}: {e}")
                return user_id
    except Exception as e:
        print(f"   Warning listing users: {e}")

    # Create new user
    created = _supabase.auth.admin.create_user(
        {
            "email": email,
            "password": password,
            "email_confirm": True,
        }
    )
    return UUID(str(created.user.id))


def seed_master():
    db = SessionLocal()
    try:
        print("=== 1. Provisioning Supabase Users & Role Profiles ===")
        gagan_student = None

        for acc in ACCOUNTS:
            email = acc["email"]
            pwd = acc["password"]
            role = acc["role"]
            print(f"Creating/updating Supabase user: {email} ({role})")
            user_id = ensure_supabase_user(email, pwd)
            print(f"   User ID: {user_id}")

            profile = db.get(Profile, user_id)
            if not profile:
                profile = Profile(id=user_id, email=email, role=role)
                db.add(profile)
            else:
                profile.role = role
                profile.email = email

            if acc["is_student"]:
                # Create or locate Student entity
                hashed = hash_roll(acc["roll_no"])
                gagan_student = db.query(Student).filter_by(hashed_roll_no=hashed).first()
                if not gagan_student:
                    gagan_student = Student(
                        id=uuid.uuid4(),
                        hashed_roll_no=hashed,
                        name=acc["name"],
                        branch=acc["branch"],
                        batch=acc["batch"],
                        cgpa=acc["cgpa"],
                        marks_10=acc["marks_10"],
                        marks_12=acc["marks_12"],
                        active_backlogs=acc["active_backlogs"],
                    )
                    db.add(gagan_student)
                    db.flush()
                else:
                    gagan_student.name = acc["name"]
                    gagan_student.branch = acc["branch"]
                    gagan_student.batch = acc["batch"]
                    gagan_student.cgpa = acc["cgpa"]
                    gagan_student.marks_10 = acc["marks_10"]
                    gagan_student.marks_12 = acc["marks_12"]
                    gagan_student.active_backlogs = acc["active_backlogs"]
                    db.flush()

                profile.student_id = gagan_student.id
                print(f"   Linked Profile -> Student: {gagan_student.name} ({gagan_student.id})")

        db.commit()

        print("\n=== 2. Seeding Companies & Historical Visits ===")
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
                "name": "Amazon",
                "role": "SDE I",
                "track": "PRODUCT",
                "criteria": {
                    "min_cgpa": 7.5,
                    "min_10th": 60.0,
                    "min_12th": 55.0,  # Gagan (58%) is ELIGIBLE!
                    "max_active_backlogs": 0,
                    "branches": [],
                    "batches": [2026],
                },
            },
            {
                "name": "Zomato",
                "role": "Software Development Engineer",
                "track": "PRODUCT",
                "criteria": {
                    "min_cgpa": 7.0,
                    "min_10th": 0.0,
                    "min_12th": 0.0,   # No board cutoff -> Gagan is ELIGIBLE!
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
                    "min_12th": 60.0,  # Gagan (58%) is BLOCKED by 12th!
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
                    "min_12th": 60.0,  # Gagan (58%) is BLOCKED by 12th!
                    "max_active_backlogs": 0,
                    "branches": [],
                    "batches": [2026],
                },
            },
            {
                "name": "Accenture",
                "role": "Associate Software Engineer",
                "track": "SERVICE",
                "criteria": {
                    "min_cgpa": 6.5,
                    "min_10th": 55.0,
                    "min_12th": 55.0,  # Gagan is ELIGIBLE!
                    "max_active_backlogs": 0,
                    "branches": [],
                    "batches": [2026],
                },
            },
        ]

        created_companies = {}
        for item in companies_seed:
            comp = (
                db.query(Company)
                .filter_by(company_name=item["name"], role_name=item["role"])
                .first()
            )
            if not comp:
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
                comp.company_track = item["track"]
                crit = db.query(CompanyCriteria).filter_by(company_id=comp.id).first()
                if crit:
                    for k, v in item["criteria"].items():
                        setattr(crit, k, v)
                else:
                    db.add(CompanyCriteria(company_id=comp.id, **item["criteria"]))
            created_companies[item["name"]] = comp

        # Seed company visits
        db.flush()
        for comp_name, comp in created_companies.items():
            visit = db.query(CompanyVisit).filter_by(company_id=comp.id, visit_date=date(2025, 9, 15)).first()
            if not visit:
                crit = db.query(CompanyCriteria).filter_by(company_id=comp.id).first()
                if crit:
                    snapshot = {
                        "min_cgpa": crit.min_cgpa,
                        "min_10th": crit.min_10th,
                        "min_12th": crit.min_12th,
                        "max_active_backlogs": crit.max_active_backlogs,
                        "branches": crit.branches,
                        "batches": crit.batches,
                    }
                    visit = CompanyVisit(
                        company_id=comp.id,
                        visit_date=date(2025, 9, 15),
                        academic_year="2025-26",
                        criteria_snapshot=snapshot,
                    )
                    db.add(visit)

        db.commit()

        print("\n=== 3. Seeding Gagan's Developer Profile & Evidence ===")
        # Developer profile
        dev_profile = db.query(StudentDeveloperProfile).filter_by(student_id=gagan_student.id).first()
        if not dev_profile:
            dev_profile = StudentDeveloperProfile(
                student_id=gagan_student.id,
                leetcode_username="gagan_sharma",
                leetcode_total_solved=420,
                leetcode_easy=140,
                leetcode_medium=220,
                leetcode_hard=60,
                leetcode_contest_rating=1780.0,
                leetcode_contests=15,
                codeforces_handle="gagan_cf",
                codeforces_rating=1350,
                codeforces_max_rating=1380,
                codeforces_rank="pupil",
                codeforces_max_rank="pupil",
                codeforces_contests=10,
                codeforces_solved_count=160,
                codechef_username="gagan_chef",
                codechef_rating=1620,
                codechef_highest_rating=1650,
                codechef_stars="3*",
                codechef_contests=8,
                github_username="gagan-dev",
                github_public_repos=14,
                github_followers=28,
                github_contributions_signal=0.82,
                portfolio_url="https://gagan-portfolio.dev",
                sync_status={"status": "SYNCED", "source": "OFFICIAL_API"},
                last_synced_at=datetime.now(timezone.utc),
            )
            db.add(dev_profile)
        else:
            dev_profile.leetcode_username = "gagan_sharma"
            dev_profile.leetcode_total_solved = 420
            dev_profile.leetcode_easy = 140
            dev_profile.leetcode_medium = 220
            dev_profile.leetcode_hard = 60
            dev_profile.leetcode_contest_rating = 1780.0
            dev_profile.codeforces_handle = "gagan_cf"
            dev_profile.codeforces_rating = 1350
            dev_profile.codeforces_max_rating = 1380
            dev_profile.github_username = "gagan-dev"
            dev_profile.github_public_repos = 14
            dev_profile.github_contributions_signal = 0.82

        # Projects
        db.query(StudentProject).filter_by(student_id=gagan_student.id).delete()
        p1 = StudentProject(
            student_id=gagan_student.id,
            title="PlaceIQ — Placement Readiness Copilot",
            description="End-to-end full-stack placement intelligence system with XGBoost OA predictor, SHAP explanations, and counterfactual simulation engine.",
            github_url="https://github.com/gagan-dev/placeiq-core",
            live_url="https://placeiq-demo.up.railway.app",
            tech_stack=["React", "FastAPI", "PostgreSQL", "XGBoost", "TailwindCSS"],
            project_type="FULL_STACK",
            complexity_score=8.8,
            verification_status="UNVERIFIED",  # Ready to be verified live during TPC demo!
            verified=False,
        )
        p2 = StudentProject(
            student_id=gagan_student.id,
            title="Distributed Key-Value Store with Raft",
            description="High-performance distributed replication log implementing Raft consensus in Go with gRPC streaming.",
            github_url="https://github.com/gagan-dev/raft-kv",
            live_url=None,
            tech_stack=["Go", "gRPC", "Docker", "Raft"],
            project_type="SYSTEMS",
            complexity_score=8.5,
            verification_status="TPC_VERIFIED",
            verified=True,
            verified_by="tpc@placeiq.edu",
            verified_at=datetime.now(timezone.utc),
            verification_note="Verified repository architecture, test suite, and concurrent lock safety.",
        )
        db.add_all([p1, p2])

        # Internship
        db.query(StudentInternship).filter_by(student_id=gagan_student.id).delete()
        intern = StudentInternship(
            student_id=gagan_student.id,
            company_name="Apex Data Systems",
            role="Software Engineering Intern",
            start_date=date(2025, 5, 1),
            end_date=date(2025, 7, 31),
            duration_months=3.0,
            description="Built real-time streaming data ingestion pipelines using FastAPI and Redis Pub/Sub, reducing data latency by 45%.",
            tech_stack=["Python", "FastAPI", "Redis", "PostgreSQL", "Docker"],
            verification_status="VERIFIED",
            verified_by="tpc@placeiq.edu",
            verified_at=datetime.now(timezone.utc),
            verification_note="Verified offer letter, work completion certificate, and mentor recommendation.",
        )
        db.add(intern)

        # Institutional Skill Assessment
        db.query(StudentSkillAssessment).filter_by(student_id=gagan_student.id).delete()
        assessment = StudentSkillAssessment(
            student_id=gagan_student.id,
            dsa_score=82.0,
            dbms_score=76.0,
            os_score=70.0,
            cn_score=74.0,
            oop_score=82.0,
            system_design_score=68.0,
            aptitude_score=74.0,
            reasoning_score=78.0,
            assessment_source="College Pre-Placement Proctored Assessment",
            assessed_at=datetime(2025, 8, 20, 10, 0, tzinfo=timezone.utc),
        )
        db.add(assessment)

        # Historical OA Results
        db.query(RecruitmentRoundResult).filter_by(student_id=gagan_student.id).delete()
        if "Amazon" in created_companies:
            amazon_comp = created_companies["Amazon"]
            amazon_visit = db.query(CompanyVisit).filter_by(company_id=amazon_comp.id).first()
            if amazon_visit:
                db.add(
                    RecruitmentRoundResult(
                        student_id=gagan_student.id,
                        company_id=amazon_comp.id,
                        visit_id=amazon_visit.id,
                        round_name="OA",
                        round_order=1,
                        appeared=True,
                        status="CLEARED",
                        raw_status="Shortlisted for Technical Round",
                        source_type="INSTITUTIONAL",
                    )
                )

        print("\n=== 4. Seeding Cohort Students for TPC Dashboard Analytics ===")
        cohort_data = [
            ("Priya Verma", "2026CSE002", "CSE", 8.9, 90.0, 88.0, 0),
            ("Rohit Nair", "2026IT014", "IT", 7.6, 82.0, 56.0, 1),
            ("Ananya Gupta", "2026CSE019", "CSE", 8.5, 88.0, 82.0, 0),
            ("Kunal Mehra", "2026ECE005", "ECE", 6.8, 75.0, 62.0, 0),
            ("Simran Kaur", "2026IT022", "IT", 7.9, 84.0, 59.0, 0),
            ("Vikram Singh", "2026CSE033", "CSE", 9.2, 94.0, 91.0, 0),
            ("Neha Joshi", "2026ECE012", "ECE", 7.1, 78.0, 70.0, 0),
            ("Aditya Roy", "2026IT009", "IT", 6.4, 70.0, 58.0, 2),
        ]
        for name, roll, branch, cgpa, m10, m12, backlogs in cohort_data:
            h = hash_roll(roll)
            if not db.query(Student).filter_by(hashed_roll_no=h).first():
                s = Student(
                    id=uuid.uuid4(),
                    hashed_roll_no=h,
                    name=name,
                    branch=branch,
                    batch=2026,
                    cgpa=cgpa,
                    marks_10=m10,
                    marks_12=m12,
                    active_backlogs=backlogs,
                )
                db.add(s)

        # Add a sample Action Plan for Gagan
        db.query(Intervention).filter_by(student_id=gagan_student.id).delete()
        action1 = Intervention(
            id=uuid.uuid4(),
            student_id=gagan_student.id,
            teacher_id="tpc@placeiq.edu",
            type="APTITUDE_REMEDIATION",
            description="Recommended 3-week Speed Aptitude & Logical Reasoning drills to improve screening clearance odds.",
            scheduled_date=date(2026, 4, 15),
            status="scheduled",
        )
        action2 = Intervention(
            id=uuid.uuid4(),
            student_id=gagan_student.id,
            teacher_id="tpc@placeiq.edu",
            type="COMPANY_TARGETING",
            description="Focus campus targeting on Product companies (Amazon, Zomato) and off-campus roles without 60% board cutoffs.",
            scheduled_date=date(2026, 4, 20),
            status="scheduled",
        )
        db.add_all([action1, action2])

        db.commit()
        print("\nAll master accounts, profiles, criteria, evidence, and cohort data seeded successfully!")
    finally:
        db.close()


if __name__ == "__main__":
    seed_master()
