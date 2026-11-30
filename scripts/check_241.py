import json
from pathlib import Path

transcript_path = Path(r"C:\Users\Dell\.gemini\antigravity\brain\c82159b6-12d9-4bc9-aee8-0a190014eaa9\.system_generated\logs\transcript.jsonl")
with open(transcript_path, "r", encoding="utf-8") as f:
    for line in f:
        d = json.loads(line)
        if d.get("step_index") == 241:
            print("Media:", d.get("media"))
            print("Truncated:", d.get("truncated_fields"))


