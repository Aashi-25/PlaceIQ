"""
seed_historical_recruitment.py — Generates Realistic Institutional Historical Recruitment Records

Populates historical recruitment round results for 2024-25 and 2025-26 seasons so the ML stage
can train on realistic institutional data.
Adheres strictly to PlaceIQ rules:
- Records have round_name = "OA".
- Appeared is True for CLEARED and NOT_CLEARED.
- Status ABSENT has appeared = False and oa_label = None.
- No future round leakage.
"""
from __future__ import annotations
import random
from datetime import date, timedelta
from uuid import uuid4
from sqlalchemy.orm import Session

from app.db import SessionLocal
from app.models.tables import Student
from app.models.placement import (
    Company,
    CompanyCriteria,
    CompanyVisit,
    RecruitmentRoundResult,
    StudentSkillAssessment,
    StudentDeveloperProfile,
)
from app.services.ingestion import hash_roll, company_key

COMPANIES = [
    {"name": "Infosys", "track": "SERVICE", "min_cgpa": 6.0, "dsa_bar": 55, "apt_bar": 60},
    {"name": "TCS Digital", "track": "SERVICE", "min_cgpa": 6.5, "dsa_bar": 60, "apt_bar": 65},
    {"name": "Wipro Elite", "track": "SERVICE", "min_cgpa": 6.0, "dsa_bar": 50, "apt_bar": 55},
    {"name": "Cognizant GenC Next", "track": "SERVICE", "min_cgpa": 6.5, "dsa_bar": 62, "apt_bar": 62},
    {"name": "Cisco", "track": "PRODUCT", "min_cgpa": 7.0, "dsa_bar": 70, "apt_bar": 70},
    {"name": "Oracle", "track": "PRODUCT", "min_cgpa": 7.5, "dsa_bar": 75, "apt_bar": 72},
    {"name": "Zoho", "track": "PRODUCT", "min_cgpa": 7.0, "dsa_bar": 78, "apt_bar": 70},
    {"name": "Amazon", "track": "PRODUCT", "min_cgpa": 7.5, "dsa_bar": 82, "apt_bar": 75},
    {"name": "Microsoft", "track": "PRODUCT", "min_cgpa": 8.0, "dsa_bar": 85, "apt_bar": 80},
    {"name": "Adobe", "track": "PRODUCT", "min_cgpa": 7.8, "dsa_bar": 84, "apt_bar": 78},
]

BRANCHES = ["CSE", "IT", "ECE", "MECH"]


def seed_historical_data(db: Session, num_students: int = 100) -> int:
    """Seed historical recruitment rounds if not already populated."""
    existing_oa = db.query(RecruitmentRoundResult).filter(RecruitmentRoundResult.round_name == "OA").count()
    if existing_oa >= 50:
        return existing_oa

    random.seed(42)

    # 1. Ensure companies and criteria exist
    company_records = {}
    for c in COMPANIES:
        norm_key = company_key(c["name"], "Software Engineer")
        comp = db.query(Company).filter(Company.normalized_key == norm_key).first()
        if not comp:
            comp = Company(
                company_name=c["name"],
                role_name="Software Engineer",
                company_track=c["track"],
                normalized_key=norm_key,
            )
            db.add(comp)
            db.flush()

        crit = db.query(CompanyCriteria).filter(CompanyCriteria.company_id == comp.id).first()
        if not crit:
            crit = CompanyCriteria(
                company_id=comp.id,
                min_cgpa=c["min_cgpa"],
                min_10th=60.0,
                min_12th=60.0,
                max_active_backlogs=0,
                branches=BRANCHES,
                batches=["2024", "2025"],
            )
            db.add(crit)
        company_records[c["name"]] = (comp, crit, c)

    db.commit()

    # 2. Create historical visits across seasons
    visits = []
    base_dates = [
        date(2024, 9, 10), date(2024, 10, 5), date(2024, 11, 15),
        date(2025, 1, 20), date(2025, 2, 18), date(2025, 3, 22),
        date(2025, 9, 8), date(2025, 10, 12), date(2025, 11, 25), date(2026, 1, 15),
    ]

    for idx, c in enumerate(COMPANIES):
        comp, crit, c_meta = company_records[c["name"]]
        v_date = base_dates[idx % len(base_dates)]
        ay = "2024-25" if v_date.year == 2024 or (v_date.year == 2025 and v_date.month < 6) else "2025-26"
        v = db.query(CompanyVisit).filter(
            CompanyVisit.company_id == comp.id,
            CompanyVisit.visit_date == v_date,
        ).first()
        if not v:
            v = CompanyVisit(
                company_id=comp.id,
                visit_date=v_date,
                academic_year=ay,
                criteria_snapshot={
                    "company_track": c["track"],
                    "min_cgpa": c["min_cgpa"],
                    "max_active_backlogs": 0,
                },
            )
            db.add(v)
            db.flush()
        visits.append((comp, crit, c_meta, v))

    db.commit()

    # 3. Create historical students with skill assessments and developer profiles in memory
    total_rounds_added = 0
    students_to_add = []
    assessments_to_add = []
    dev_profiles_to_add = []
    rounds_to_add = []

    # Pre-fetch existing hashed_rolls
    existing_rolls = {s.hashed_roll_no for s in db.query(Student.hashed_roll_no).all()}

    for i in range(1, num_students + 1):
        batch = random.choice(["2024", "2025"])
        roll_no = f"{batch}HIST{i:03d}"
        h_roll = hash_roll(roll_no)

        if h_roll in existing_rolls:
            continue

        student_id = uuid4()
        cgpa = round(random.gauss(7.4, 0.9), 2)
        cgpa = max(5.5, min(9.9, cgpa))
        backlogs = 0 if random.random() > 0.15 else random.randint(1, 2)
        student = Student(
            id=student_id,
            hashed_roll_no=h_roll,
            name=f"Historical Student {i}",
            branch=random.choice(BRANCHES),
            batch=batch,
            cgpa=cgpa,
            marks_10=round(random.uniform(65, 95), 1),
            marks_12=round(random.uniform(60, 92), 1),
            active_backlogs=backlogs,
        )
        students_to_add.append(student)

        # Skill assessment
        base_skill = (cgpa / 10.0) * 80.0
        dsa_score = max(30.0, min(98.0, round(base_skill + random.gauss(0, 12), 1)))
        apt_score = max(35.0, min(98.0, round(base_skill + random.gauss(0, 10), 1)))
        reas_score = max(35.0, min(98.0, round(base_skill + random.gauss(0, 10), 1)))
        core_cs = max(30.0, min(98.0, round(base_skill + random.gauss(0, 10), 1)))

        assess = StudentSkillAssessment(
            student_id=student_id,
            dsa_score=dsa_score,
            aptitude_score=apt_score,
            reasoning_score=reas_score,
            dbms_score=core_cs,
            os_score=core_cs,
            cn_score=core_cs,
            oop_score=core_cs,
            assessment_source="INSTITUTIONAL_MOCK",
            assessed_at=date(int(batch) - 1, 8, 15),
        )
        assessments_to_add.append(assess)

        # Dev profile
        lc_solved = int(max(10, dsa_score * 3.5 + random.gauss(0, 30)))
        dev = StudentDeveloperProfile(
            student_id=student_id,
            leetcode_total_solved=lc_solved,
            leetcode_contest_rating=float(1200 + dsa_score * 8),
            codeforces_rating=int(900 + dsa_score * 7),
            codechef_rating=int(1200 + dsa_score * 7),
        )
        dev_profiles_to_add.append(dev)

        # Generate 2 to 4 OA round appearances per student
        sample_visits = random.sample(visits, k=min(len(visits), random.randint(2, 4)))
        sample_visits.sort(key=lambda item: item[3].visit_date)

        for comp, crit, comp_meta, v in sample_visits:
            is_absent = random.random() < 0.06
            if is_absent:
                status = "ABSENT"
                appeared = False
            else:
                appeared = True
                dsa_margin = dsa_score - comp_meta["dsa_bar"]
                apt_margin = apt_score - comp_meta["apt_bar"]
                score_index = dsa_margin * 0.55 + apt_margin * 0.45
                cleared = score_index + random.gauss(0, 10) > 0
                status = "CLEARED" if cleared else "NOT_CLEARED"

            res = RecruitmentRoundResult(
                student_id=student_id,
                company_id=comp.id,
                visit_id=v.id,
                round_name="OA",
                round_order=1,
                appeared=appeared,
                status=status,
                raw_status=status,
                source_type="SYNTHETIC_DEMO",
            )
            rounds_to_add.append(res)
            total_rounds_added += 1

    if students_to_add:
        db.add_all(students_to_add)
        db.flush()
        db.add_all(assessments_to_add)
        db.add_all(dev_profiles_to_add)
        db.flush()
        db.add_all(rounds_to_add)
        db.commit()

    return total_rounds_added


if __name__ == "__main__":
    db = SessionLocal()
    try:
        count = seed_historical_data(db, num_students=120)
        print(f"Seeded {count} historical recruitment round outcomes successfully!")
    finally:
        db.close()
