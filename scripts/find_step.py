import json
from pathlib import Path

transcript_path = Path(r"C:\Users\Dell\.gemini\antigravity\brain\c82159b6-12d9-4bc9-aee8-0a190014eaa9\.system_generated\logs\transcript_full.jsonl")
transcript_path = Path(r"C:\Users\Dell\.gemini\antigravity\brain\c82159b6-12d9-4bc9-aee8-0a190014eaa9\.system_generated\logs\transcript.jsonl")
full_transcript_path = Path(r"C:\Users\Dell\.gemini\antigravity\brain\c82159b6-12d9-4bc9-aee8-0a190014eaa9\.system_generated\logs\transcript_full.jsonl")
with open(full_transcript_path, "r", encoding="utf-8") as f:
    lines = f.readlines()

d = json.loads(lines[236])
content = d.get("content", "")
print("Step:", d.get("step_index"))
print("Type:", d.get("type"))
print("Length in transcript_full:", len(content))
print("Start:\n", content[:250])
print("End:\n", content[-250:])














