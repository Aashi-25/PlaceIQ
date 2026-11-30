import openpyxl
import pandas as pd
from pathlib import Path

user_dir = Path(r"C:\Users\Dell\.gemini\antigravity\brain\c82159b6-12d9-4bc9-aee8-0a190014eaa9\.user_uploaded")

for xlsx_file in sorted(user_dir.glob("*.xlsx")):
    print("=" * 60)
    print(f"File: {xlsx_file.name}")
    try:
        xl = pd.ExcelFile(xlsx_file)
        print("Sheets:", xl.sheet_names)
        for sheet in xl.sheet_names:
            df = xl.parse(sheet)
            print(f"  Sheet '{sheet}': shape={df.shape}")
            print(f"  Columns: {list(df.columns[:10])}")
            if len(df) > 0:
                print(f"  Head(1):\n{df.head(1).to_dict(orient='records')}")
    except Exception as e:
        print("Error reading:", e)
