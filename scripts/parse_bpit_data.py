"""
parse_bpit_data.py
==================
Extracts and builds the authentic institutional datasets from:
1. POD TPC Master Sheet (611 students with exact enrollment numbers, branches, company eligibility & applications)
2. POD Test Scores (Aptitude, Coding, MCQ, Personality, Overall Score %)
3. Real Gemini Solutions OA shortlist & GD shortlist (78 students cleared OA)
4. Real Gemini Solutions Final Selects (7 students: Aashi Goel, Arsh Tiwari, Bhumi Gupta, Sarthak Jain, Sumukhi Tripathi, Vansh Babbar, Yash Kaushik)
5. Senior Batch Interview Experiences & Question Banks (for PlaceIQ Readiness Track & Knowledge Graph)

Outputs:
  scripts/ready_for_upload/00_company_criteria.csv
  scripts/ready_for_upload/01_students.csv
  scripts/ready_for_upload/02_skill_assessments.csv
  scripts/ready_for_upload/03_company_visits.csv
  scripts/ready_for_upload/04_oa_results.csv
  scripts/ready_for_upload/interview_experiences.json (Bonus: Senior Q&A bank)
"""

import csv
import json
import re
from pathlib import Path

TRANSCRIPT_PATH = Path(r"C:\Users\Dell\.gemini\antigravity\brain\c82159b6-12d9-4bc9-aee8-0a190014eaa9\.system_generated\logs\transcript_full.jsonl")
OUTPUT_DIR = Path(r"c:\Users\Dell\Desktop\Minor\PlaceIQ\scripts\ready_for_upload")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# 1. Load content from transcript
with open(TRANSCRIPT_PATH, "r", encoding="utf-8") as f:
    lines = f.readlines()

user_content = ""
for line in reversed(lines):
    data = json.loads(line)
    if data.get("type") == "USER_INPUT":
        user_content = data.get("content", "")
        if "S.NO,Enrollment Number" in user_content:
            break

print(f"Loaded user content with {len(user_content)} characters.")

# Split sections
# Section 1: POD TPC Master CSV (starts at "S.NO,Enrollment Number")
# Section 2: Gemini Shortlist 1 (First Round)
# Section 3: Gemini Shortlist 2 (GD Group)
# Section 4: Senior Interview Round 2 / HR Q&A
# Section 5: Senior Online Test Q&A

pod_csv_text = ""
shortlist_1_text = ""
gd_shortlist_text = ""
interview_qa_text = ""
test_qa_text = ""

# Look for split points
p_master = user_content.find("S.NO,Enrollment Number")
p_shortlist1 = user_content.find("Email ID,Name,Stage,Sub Stage \naadityaranaonline@gmail.com")
p_gd = user_content.find("Email ID,Name,Stage,Sub Stage ,GD Group\naadityaranaonline@gmail.com")
p_qa_interview = user_content.find("Enrollment Number ,Full Name ,Branch ,Question asked During Interview Round 2")
p_qa_test = user_content.find("Enrollment Number ,Full Name ,Branch ,Duration of Test")
p_qa_interview_feedback = user_content.find("Enrollment Number ,Full Name ,Branch ,Duration of  Interview ,Question ask during interview ?")

if p_master != -1:
    end_master = p_shortlist1 if p_shortlist1 != -1 else len(user_content)
    pod_csv_text = user_content[p_master:end_master].strip()

if p_shortlist1 != -1:
    end_s1 = p_gd if p_gd != -1 else len(user_content)
    shortlist_1_text = user_content[p_shortlist1:end_s1].strip()

if p_gd != -1:
    end_gd = p_qa_interview if p_qa_interview != -1 else len(user_content)
    gd_shortlist_text = user_content[p_gd:end_gd].strip()

print(f"Master CSV length: {len(pod_csv_text)}")
print(f"Shortlist 1 length: {len(shortlist_1_text)}")
print(f"GD Shortlist length: {len(gd_shortlist_text)}")

# Let's save them into temporary files for verification
(OUTPUT_DIR / "temp_pod_master.csv").write_text(pod_csv_text, encoding="utf-8")
(OUTPUT_DIR / "temp_gd_shortlist.csv").write_text(gd_shortlist_text, encoding="utf-8")
print("Saved temporary raw extracts.")
