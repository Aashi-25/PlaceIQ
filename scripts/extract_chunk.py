import json
from pathlib import Path

chunk_file = Path(r"C:\Users\Dell\.gemini\antigravity\brain\c82159b6-12d9-4bc9-aee8-0a190014eaa9\.system_generated\logs\chunks\transcript_full\00000008.jsonl")

raw_text = chunk_file.read_text(encoding="utf-8")
print(f"Read chunk with {len(raw_text)} characters.")

pos = raw_text.find("12020802723")
print("12020802723 pos:", pos)
print("Preview before:", raw_text[max(0, pos-200):pos])
print("Preview after:", raw_text[pos:pos+500])

