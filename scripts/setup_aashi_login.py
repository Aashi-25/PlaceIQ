"""
setup_aashi_login.py
====================
Configures Supabase Auth & PlaceIQ profile for Aashi:
1. Links profile to Aashi Goel (BPIT 2027 CSE, Roll: 36620802723, Gemini Select)
2. Sets a simple, known password: Password123!
3. Supports both emails:
   - aashi177csea23@bpitindia.edu.in (College domain)
   - aashi25goel@gmail.com (Personal / POD sheet email)
"""

import sys
from pathlib import Path
from uuid import UUID

backend_dir = Path(r"c:\Users\Dell\Desktop\Minor\PlaceIQ\backend")
sys.path.insert(0, str(backend_dir))

from app.auth import _supabase
from app.db import SessionLocal
from app.models.tables import Student
from app.models.placement import Profile

PASSWORD = "Password123!"

def setup():
    db = SessionLocal()
    print("Connecting...")

    # 1. Locate Aashi Goel in students table
    aashi = db.query(Student).filter(Student.name.ilike("%Aashi Goel%")).first()
    if not aashi:
        print("Error: Aashi Goel not found in students table!")
        return

    print(f"Found student record: {aashi.name} (ID: {aashi.id})")

    # 2. Check / update existing Supabase user
    target_emails = ["aashi177csea23@bpitindia.edu.in", "aashi25goel@gmail.com"]

    for email in target_emails:
        print(f"\nSetting up login for: {email}")
        
        # Check if user exists in Supabase
        user_id = None
        try:
            users = _supabase.auth.admin.list_users()
            for u in users:
                if u.email.lower() == email.lower():
                    user_id = u.id
                    break
        except Exception as e:
            print("Error listing users:", e)

        if user_id:
            print(f"Updating existing Supabase user {user_id}...")
            _supabase.auth.admin.update_user_by_id(user_id, {"password": PASSWORD})
        else:
            print(f"Creating new Supabase user for {email}...")
            resp = _supabase.auth.admin.create_user({
                "email": email,
                "password": PASSWORD,
                "email_confirm": True,
            })
            user_id = resp.user.id

        user_uuid = UUID(str(user_id))
        print(f"Supabase User UUID: {user_uuid}")

        # 3. Ensure profile in PostgreSQL database
        profile = db.get(Profile, user_uuid)
        if profile is None:
            # Check if profile exists by email
            profile = db.query(Profile).filter(Profile.email == email).first()

        if profile is None:
            profile = Profile(id=user_uuid, email=email, role="STUDENT", student_id=aashi.id)
            db.add(profile)
            print(f"Created new Profile linked to {aashi.name}.")
        else:
            profile.role = "STUDENT"
            profile.student_id = aashi.id
            profile.email = email
            print(f"Updated Profile linked to {aashi.name}.")

        db.commit()

    print("\n" + "=" * 60)
    print("AASHI LOGIN SETUP COMPLETE!")
    print(f"Email:    aashi25goel@gmail.com  (or aashi177csea23@bpitindia.edu.in)")
    print(f"Password: {PASSWORD}")
    print(f"Role:     STUDENT")
    print(f"Student:  {aashi.name} (ID: {aashi.id})")
    print("=" * 60)

    db.close()

if __name__ == "__main__":
    setup()
