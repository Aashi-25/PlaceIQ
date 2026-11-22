"""
seed_bpit_data.py — Seeds Bhagwan Parshuram Institute of Technology (BPIT) POD companies,
criteria, and realistic student profiles across CSE, CSE-DS, IT, ECE, EEE.
"""
import uuid
import datetime
from sqlalchemy.orm import Session
from app.db import SessionLocal
from app.models.tables import Student, Attendance, Mark
from app.models.placement import (
    Company,
    CompanyCriteria,
    CompanyVisit,
    Profile,
    StudentDeveloperProfile,
    StudentProject,
    StudentInternship,
    StudentSkillAssessment,
    RecruitmentRoundResult,
)
from app.services.ingestion import hash_roll, company_key

BPIT_BRANCHES_ALL = ["CSE", "CSE-DS", "IT", "ECE", "EEE", "AIDS"]
BPIT_BRANCHES_TECH_CORE = ["CSE", "CSE-DS", "IT", "AIDS"]
BPIT_BRANCHES_TECH_EXT = ["CSE", "CSE-DS", "IT", "ECE", "AIDS"]

BPIT_COMPANIES = [
    {
        "name": "RTDS",
        "role": "Intern - Cloud Sales",
        "track": "SERVICE",
        "criteria": {
            "min_cgpa": 6.0,
            "min_10th": 60.0,
            "min_12th": 60.0,
            "max_active_backlogs": 0,
            "branches": BPIT_BRANCHES_TECH_CORE,
            "batches": [2024, 2025, 2026, 2027],
            "additional_criteria": {
                "package_lpa": 6.0,
                "stipend": 20000,
                "location": "Gurugram",
                "rounds": ["Virtual Group Discussion", "IQ & Sales Aptitude Test", "In-person Interview"],
            },
        },
    },
    {
        "name": "Info Edge",
        "role": "SDET (Software Development Engineer in Testing)",
        "track": "PRODUCT",
        "criteria": {
            "min_cgpa": 7.0,
            "min_10th": 65.0,
            "min_12th": 65.0,
            "max_active_backlogs": 0,
            "branches": BPIT_BRANCHES_ALL,
            "batches": [2024, 2025, 2026, 2027],
            "additional_criteria": {
                "package_lpa": 10.0,
                "stipend": 30000,
                "location": "Pan India",
                "rounds": ["Online Assessment", "Technical Interview 1 (Automation/Java)", "HR Round"],
            },
        },
    },
    {
        "name": "Josh Technology Group",
        "role": "Software Developer",
        "track": "PRODUCT",
        "criteria": {
            "min_cgpa": 7.5,
            "min_10th": 70.0,
            "min_12th": 70.0,
            "max_active_backlogs": 0,
            "branches": BPIT_BRANCHES_TECH_EXT,
            "batches": [2024, 2025, 2026, 2027],
            "additional_criteria": {
                "package_lpa": 14.88,
                "stipend": 27500,
                "location": "Gurugram",
                "notes": "Strict 0 lifetime backpapers allowed",
                "rounds": ["OA (DSA & Algorithms)", "Tech Round 1 (Problem Solving)", "Tech Round 2 (System Design)", "Culture Fit"],
            },
        },
    },
    {
        "name": "Josh Technology Group",
        "role": "Front End Developer",
        "track": "PRODUCT",
        "criteria": {
            "min_cgpa": 7.0,
            "min_10th": 70.0,
            "min_12th": 70.0,
            "max_active_backlogs": 0,
            "branches": BPIT_BRANCHES_TECH_EXT,
            "batches": [2024, 2025, 2026, 2027],
            "additional_criteria": {
                "package_lpa": 12.598,
                "stipend": 20000,
                "location": "Gurugram",
                "rounds": ["Online Assessment (JS/CSS/DSA)", "Machine Coding Round", "Tech Interview"],
            },
        },
    },
    {
        "name": "Josh Technology Group",
        "role": "Software Quality Analyst",
        "track": "PRODUCT",
        "criteria": {
            "min_cgpa": 6.5,
            "min_10th": 65.0,
            "min_12th": 65.0,
            "max_active_backlogs": 0,
            "branches": BPIT_BRANCHES_TECH_EXT,
            "batches": [2024, 2025, 2026, 2027],
            "additional_criteria": {
                "package_lpa": 5.985,
                "stipend": 22500,
                "location": "Gurugram",
                "rounds": ["Aptitude & Testing Assessment", "Tech Interview", "HR Round"],
            },
        },
    },
    {
        "name": "Josh Technology Group",
        "role": "SDET",
        "track": "PRODUCT",
        "criteria": {
            "min_cgpa": 6.8,
            "min_10th": 65.0,
            "min_12th": 65.0,
            "max_active_backlogs": 0,
            "branches": BPIT_BRANCHES_TECH_EXT,
            "batches": [2024, 2025, 2026, 2027],
            "additional_criteria": {
                "package_lpa": 7.98,
                "stipend": 22500,
                "location": "Gurugram",
                "rounds": ["Coding & QA Assessment", "Tech Interview 1", "Tech Interview 2"],
            },
        },
    },
    {
        "name": "Xcelore Pvt Ltd",
        "role": "Trainee Software Engineer",
        "track": "SERVICE",
        "criteria": {
            "min_cgpa": 7.0,  # 70% in B.Tech
            "min_10th": 70.0,
            "min_12th": 70.0,
            "max_active_backlogs": 0,
            "branches": BPIT_BRANCHES_ALL,
            "batches": [2024, 2025, 2026, 2027],
            "additional_criteria": {
                "package_lpa": 4.5,
                "stipend": 15000,
                "location": "Noida",
                "notes": "Mandatory 70% throughout 10th, 12th and B.Tech",
                "rounds": ["Online Technical & Aptitude Test", "Technical Interview", "HR Round"],
            },
        },
    },
    {
        "name": "Consultadd Services",
        "role": "Software Engineer Level 1",
        "track": "SERVICE",
        "criteria": {
            "min_cgpa": 7.0,
            "min_10th": 65.0,
            "min_12th": 65.0,
            "max_active_backlogs": 0,
            "branches": BPIT_BRANCHES_TECH_CORE,
            "batches": [2024, 2025, 2026, 2027],
            "additional_criteria": {
                "package_lpa": 10.0,
                "stipend": 30000,
                "location": "Pune",
                "rounds": ["OA Assessment", "Live Technical Interview", "Management Interview"],
            },
        },
    },
    {
        "name": "Namma Yatri",
        "role": "Software Development Engineer",
        "track": "PRODUCT",
        "criteria": {
            "min_cgpa": 7.5,
            "min_10th": 70.0,
            "min_12th": 70.0,
            "max_active_backlogs": 0,
            "branches": BPIT_BRANCHES_ALL,
            "batches": [2024, 2025, 2026, 2027],
            "additional_criteria": {
                "package_lpa": 15.0,
                "stipend": 40000,
                "location": "Bangalore",
                "rounds": ["Coding Assessment (HackerEarth/LeetCode Medium-Hard)", "System Design & Architecture", "Founder / Culture Round"],
            },
        },
    },
    {
        "name": "TRAVCLAN",
        "role": "Business Analyst Intern",
        "track": "PRODUCT",
        "criteria": {
            "min_cgpa": 7.0,
            "min_10th": 70.0,
            "min_12th": 70.0,
            "max_active_backlogs": 0,
            "branches": BPIT_BRANCHES_ALL,
            "batches": [2024, 2025, 2026, 2027],
            "additional_criteria": {
                "package_lpa": 5.4,
                "stipend": 30000,
                "location": "Delhi",
                "notes": "70% in 10th, 12th & B.Tech",
                "rounds": ["Business Case Study & SQL Assessment", "Product Analyst Interview", "Director Round"],
            },
        },
    },
    {
        "name": "Gemini Solutions",
        "role": "Software Developer Trainee (SDET)",
        "track": "SERVICE",
        "criteria": {
            "min_cgpa": 6.8,
            "min_10th": 60.0,
            "min_12th": 60.0,
            "max_active_backlogs": 0,
            "branches": BPIT_BRANCHES_TECH_CORE,
            "batches": [2024, 2025, 2026, 2027],
            "additional_criteria": {
                "package_lpa": 7.0,
                "stipend": 21200,
                "location": "Gurugram",
                "rounds": ["Aptitude & Programming Test", "Technical Interview 1", "HR Round"],
            },
        },
    },
    {
        "name": "CG Infinity",
        "role": "Consultant 1 - Software Developer",
        "track": "SERVICE",
        "criteria": {
            "min_cgpa": 7.5,  # 75% in B.Tech
            "min_10th": 65.0,
            "min_12th": 65.0,
            "max_active_backlogs": 0,
            "branches": BPIT_BRANCHES_TECH_CORE,
            "batches": [2024, 2025, 2026, 2027],
            "additional_criteria": {
                "package_lpa": 7.0,
                "stipend": 20000,
                "location": "Noida",
                "notes": "75% in B.Tech mandatory",
                "rounds": ["Cognitive & Coding Test", "Technical Assessment Round", "HR Interview"],
            },
        },
    },
    {
        "name": "PlanetSpark",
        "role": "Business Development Counsellor (BDC)",
        "track": "SERVICE",
        "criteria": {
            "min_cgpa": 5.5,
            "min_10th": 55.0,
            "min_12th": 55.0,
            "max_active_backlogs": 1,
            "branches": BPIT_BRANCHES_ALL,
            "batches": [2024, 2025, 2026, 2027],
            "additional_criteria": {
                "package_lpa": 7.2,
                "stipend": 21400,
                "location": "Gurugram",
                "notes": "Open to all branches, allows up to 1 active backlog",
                "rounds": ["Group Discussion", "Communication & Sales Simulation", "Personal Interview"],
            },
        },
    },
]

BPIT_STUDENTS = [
    {
        "name": "Aashi Sharma",
        "email": "aashi177csea23@bpitindia.edu.in",
        "enrollment_no": "17709602723",
        "branch": "CSE",
        "batch": 2026,
        "cgpa": 8.92,
        "marks_10": 92.4,
        "marks_12": 88.6,
        "active_backlogs": 0,
        "department": "Computer Science & Engineering",
        "dev": {
            "leetcode_total_solved": 340,
            "leetcode_easy": 110,
            "leetcode_medium": 190,
            "leetcode_hard": 40,
            "codeforces_rating": 1460,
            "codeforces_solved_count": 85,
            "codechef_rating": 1680,
            "github_public_repos": 14,
            "github_followers": 28,
            "github_contributions_signal": 0.85,
        },
        "assessments": {
            "dsa_score": 92.0,
            "dbms_score": 88.0,
            "os_score": 85.0,
            "cn_score": 84.0,
            "oop_score": 90.0,
            "system_design_score": 82.0,
            "aptitude_score": 91.0,
            "reasoning_score": 89.0,
        },
        "projects": [
            {
                "title": "PlaceIQ Placement Intelligence Platform",
                "tech_stack": ["FastAPI", "React", "Python", "SQLAlchemy", "PostgreSQL", "SHAP"],
                "github_url": "https://github.com/aashi-sharma/PlaceIQ",
                "has_readme": True,
                "commit_count": 128,
                "is_deployed": True,
                "deployed_url": "https://placeiq-bpit.vercel.app",
            },
            {
                "title": "Distributed Cloud Task Scheduler",
                "tech_stack": ["Go", "Redis", "Docker", "gRPC"],
                "github_url": "https://github.com/aashi-sharma/distributed-scheduler",
                "has_readme": True,
                "commit_count": 64,
                "is_deployed": False,
            },
        ],
    },
    {
        "name": "Harsh Gupta",
        "email": "harsh042cseds23@bpitindia.edu.in",
        "enrollment_no": "04209611923",
        "branch": "CSE-DS",
        "batch": 2026,
        "cgpa": 7.65,
        "marks_10": 84.0,
        "marks_12": 81.5,
        "active_backlogs": 0,
        "department": "CSE - Data Science",
        "dev": {
            "leetcode_total_solved": 210,
            "leetcode_easy": 80,
            "leetcode_medium": 115,
            "leetcode_hard": 15,
            "codeforces_rating": 1320,
            "github_public_repos": 10,
            "github_contributions_signal": 0.72,
        },
        "assessments": {
            "dsa_score": 78.0,
            "dbms_score": 84.0,
            "os_score": 75.0,
            "cn_score": 74.0,
            "oop_score": 80.0,
            "aptitude_score": 82.0,
            "reasoning_score": 80.0,
        },
        "projects": [
            {
                "title": "Predictive Placement Analytics using Random Forest",
                "tech_stack": ["Python", "scikit-learn", "Flask", "Pandas"],
                "github_url": "https://github.com/harsh-gupta/placement-predictor",
                "has_readme": True,
                "commit_count": 45,
            }
        ],
    },
    {
        "name": "Rohan Verma",
        "email": "rohan089it23@bpitindia.edu.in",
        "enrollment_no": "08909603123",
        "branch": "IT",
        "batch": 2026,
        "cgpa": 6.85,
        "marks_10": 68.0,
        "marks_12": 67.0,
        "active_backlogs": 0,
        "department": "Information Technology",
        "dev": {
            "leetcode_total_solved": 95,
            "leetcode_easy": 60,
            "leetcode_medium": 35,
            "leetcode_hard": 0,
            "github_public_repos": 6,
            "github_contributions_signal": 0.50,
        },
        "assessments": {
            "dsa_score": 64.0,
            "dbms_score": 70.0,
            "os_score": 65.0,
            "cn_score": 62.0,
            "oop_score": 68.0,
            "aptitude_score": 72.0,
            "reasoning_score": 70.0,
        },
        "projects": [
            {
                "title": "Campus Event Management Web App",
                "tech_stack": ["Node.js", "Express", "MongoDB", "React"],
                "github_url": "https://github.com/rohan-verma/event-hub",
                "has_readme": True,
                "commit_count": 30,
            }
        ],
    },
    {
        "name": "Tanvi Malhotra",
        "email": "tanvi112ece23@bpitindia.edu.in",
        "enrollment_no": "11209602823",
        "branch": "ECE",
        "batch": 2026,
        "cgpa": 8.12,
        "marks_10": 89.0,
        "marks_12": 85.0,
        "active_backlogs": 0,
        "department": "Electronics & Communication",
        "dev": {
            "leetcode_total_solved": 160,
            "leetcode_easy": 70,
            "leetcode_medium": 85,
            "leetcode_hard": 5,
            "github_public_repos": 8,
            "github_contributions_signal": 0.65,
        },
        "assessments": {
            "dsa_score": 74.0,
            "dbms_score": 72.0,
            "os_score": 70.0,
            "cn_score": 78.0,
            "oop_score": 75.0,
            "aptitude_score": 85.0,
            "reasoning_score": 83.0,
        },
        "projects": [
            {
                "title": "IoT Smart Attendance System with ESP32",
                "tech_stack": ["C++", "ESP32", "Firebase", "Flutter"],
                "github_url": "https://github.com/tanvi-m/iot-attendance",
                "has_readme": True,
                "commit_count": 38,
            }
        ],
    },
    {
        "name": "Aman Malik",
        "email": "aman055eee23@bpitindia.edu.in",
        "enrollment_no": "05509604923",
        "branch": "EEE",
        "batch": 2026,
        "cgpa": 6.40,
        "marks_10": 62.0,
        "marks_12": 65.0,
        "active_backlogs": 1,
        "department": "Electrical & Electronics",
        "dev": {
            "leetcode_total_solved": 45,
            "leetcode_easy": 35,
            "leetcode_medium": 10,
            "leetcode_hard": 0,
            "github_public_repos": 4,
            "github_contributions_signal": 0.35,
        },
        "assessments": {
            "dsa_score": 55.0,
            "dbms_score": 58.0,
            "os_score": 52.0,
            "cn_score": 50.0,
            "oop_score": 56.0,
            "aptitude_score": 68.0,
            "reasoning_score": 66.0,
        },
        "projects": [
            {
                "title": "Microcontroller Based Solar Power Tracker",
                "tech_stack": ["Arduino", "Embedded C", "MATLAB"],
                "github_url": "https://github.com/aman-malik/solar-tracker",
                "has_readme": True,
                "commit_count": 18,
            }
        ],
    },
]


def seed_bpit():
    with SessionLocal() as db:
        print(" Seeding BPIT POD Recruiters & Criteria...")
        today = datetime.date.today()

        for c_data in BPIT_COMPANIES:
            norm_key = company_key(c_data["name"], c_data["role"])
            comp = db.query(Company).filter_by(normalized_key=norm_key).first()
            if not comp:
                comp = Company(
                    company_name=c_data["name"],
                    role_name=c_data["role"],
                    company_track=c_data["track"],
                    normalized_key=norm_key,
                )
                db.add(comp)
                db.flush()
                print(f"  + Added Company: {c_data['name']} - {c_data['role']}")
            else:
                comp.company_track = c_data["track"]
                db.flush()
                print(f"  * Updated Company: {c_data['name']} - {c_data['role']}")

            crit = db.query(CompanyCriteria).filter_by(company_id=comp.id).first()
            crit_fields = c_data["criteria"]
            if not crit:
                crit = CompanyCriteria(
                    company_id=comp.id,
                    min_cgpa=crit_fields["min_cgpa"],
                    min_10th=crit_fields["min_10th"],
                    min_12th=crit_fields["min_12th"],
                    max_active_backlogs=crit_fields["max_active_backlogs"],
                    branches=crit_fields["branches"],
                    batches=crit_fields["batches"],
                    additional_criteria=crit_fields["additional_criteria"],
                )
                db.add(crit)
            else:
                crit.min_cgpa = crit_fields["min_cgpa"]
                crit.min_10th = crit_fields["min_10th"]
                crit.min_12th = crit_fields["min_12th"]
                crit.max_active_backlogs = crit_fields["max_active_backlogs"]
                crit.branches = crit_fields["branches"]
                crit.batches = crit_fields["batches"]
                crit.additional_criteria = crit_fields["additional_criteria"]

            # Create or update active CompanyVisit
            visit = db.query(CompanyVisit).filter_by(company_id=comp.id, visit_date=today).first()
            if not visit:
                visit = CompanyVisit(
                    company_id=comp.id,
                    visit_date=today,
                    academic_year="2025-2026",
                    criteria_snapshot=crit_fields,
                )
                db.add(visit)

        db.commit()
        print("  All 13 BPIT Companies & Criteria committed.")

        print("\n Seeding BPIT Student Profiles...")
        for s_info in BPIT_STUDENTS:
            # Check if student exists by email or name
            student = None
            if s_info.get("email"):
                student = db.query(Student).filter_by(email=s_info["email"]).first()
            if not student:
                student = db.query(Student).filter(Student.name.ilike(s_info["name"])).first()

            if not student:
                student = Student(
                    name=s_info["name"],
                    email=s_info["email"],
                    enrollment_no=s_info["enrollment_no"],
                    hashed_roll_no=hash_roll(s_info["enrollment_no"]),
                    branch=s_info["branch"],
                    batch=s_info["batch"],
                    cgpa=s_info["cgpa"],
                    marks_10=s_info["marks_10"],
                    marks_12=s_info["marks_12"],
                    active_backlogs=s_info["active_backlogs"],
                    department=s_info["department"],
                )
                db.add(student)
                db.flush()
                print(f"  + Added BPIT Student: {s_info['name']} ({s_info['branch']})")
            else:
                student.email = s_info["email"]
                student.enrollment_no = s_info["enrollment_no"]
                student.hashed_roll_no = hash_roll(s_info["enrollment_no"])
                student.branch = s_info["branch"]
                student.batch = s_info["batch"]
                student.cgpa = s_info["cgpa"]
                student.marks_10 = s_info["marks_10"]
                student.marks_12 = s_info["marks_12"]
                student.active_backlogs = s_info["active_backlogs"]
                student.department = s_info["department"]
                db.flush()
                print(f"  * Updated BPIT Student: {s_info['name']} ({s_info['branch']})")

            # Link or update Profile
            prof = db.query(Profile).filter_by(student_id=student.id).first()
            if not prof:
                # Find profile with matching email
                prof = db.query(Profile).filter_by(email=s_info["email"]).first()
                if prof:
                    prof.student_id = student.id
                    prof.role = "STUDENT"
            else:
                prof.email = s_info["email"]

            # Developer Profile
            dev_data = s_info.get("dev", {})
            dev = db.query(StudentDeveloperProfile).filter_by(student_id=student.id).first()
            if not dev:
                dev = StudentDeveloperProfile(
                    student_id=student.id,
                    leetcode_total_solved=dev_data.get("leetcode_total_solved", 0),
                    leetcode_easy=dev_data.get("leetcode_easy", 0),
                    leetcode_medium=dev_data.get("leetcode_medium", 0),
                    leetcode_hard=dev_data.get("leetcode_hard", 0),
                    codeforces_rating=dev_data.get("codeforces_rating"),
                    codeforces_solved_count=dev_data.get("codeforces_solved_count", 0),
                    codechef_rating=dev_data.get("codechef_rating"),
                    github_public_repos=dev_data.get("github_public_repos", 0),
                    github_followers=dev_data.get("github_followers", 0),
                    github_contributions_signal=dev_data.get("github_contributions_signal", 0.0),
                )
                db.add(dev)
            else:
                for k, v in dev_data.items():
                    setattr(dev, k, v)

            # Skill Assessment
            assess_data = s_info.get("assessments")
            if assess_data:
                assess = db.query(StudentSkillAssessment).filter_by(student_id=student.id).first()
                if not assess:
                    assess = StudentSkillAssessment(
                        student_id=student.id,
                        assessed_at=today,
                        assessment_source="BPIT Mock Assessment 2026",
                        **assess_data,
                    )
                    db.add(assess)
                else:
                    for k, v in assess_data.items():
                        setattr(assess, k, v)

            # Projects
            for proj in s_info.get("projects", []):
                p_obj = db.query(StudentProject).filter_by(student_id=student.id, title=proj["title"]).first()
                if not p_obj:
                    p_obj = StudentProject(
                        student_id=student.id,
                        title=proj["title"],
                        description=f"Engineered with {', '.join(proj.get('tech_stack', []))}.",
                        tech_stack=proj.get("tech_stack", []),
                        github_url=proj.get("github_url"),
                        live_url=proj.get("deployed_url"),
                        project_type="FULL_STACK",
                        complexity_score=8.5,
                        verified=True,
                        verification_status="AUTO_VERIFIED",
                    )
                    db.add(p_obj)

        db.commit()
        print("  All BPIT Students and diagnostic evidence committed successfully!")


if __name__ == "__main__":
    seed_bpit()
