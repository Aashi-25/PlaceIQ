"""Provision an existing Supabase user's access using a trusted operator's DB connection."""
import argparse
from uuid import UUID
from app.db import SessionLocal
from app.models.placement import Profile
from app.models.tables import Student


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("user_id", type=UUID)
    parser.add_argument("email")
    parser.add_argument("role", choices=["ADMIN", "TPC_COORDINATOR", "MENTOR", "STUDENT"])
    parser.add_argument("--student-id", type=UUID)
    args = parser.parse_args()
    if args.role == "STUDENT" and args.student_id is None:
        parser.error("STUDENT requires --student-id")
    with SessionLocal.begin() as db:
        if args.student_id and not db.get(Student, args.student_id):
            parser.error("Student does not exist")
        profile = db.get(Profile, args.user_id) or Profile(id=args.user_id)
        profile.email, profile.role, profile.student_id = args.email, args.role, args.student_id
        db.add(profile)
    print("Profile saved")
