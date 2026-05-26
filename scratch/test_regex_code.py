import re
import pandas as pd

excel_path = r"f:\Desktop\Sata Solver\Faculty Subject (1) (1).xlsx"
xl = pd.ExcelFile(excel_path)
df_etech = xl.parse("ETECH SUB")
df_sub = xl.parse("SUB LIST")

code_pattern = re.compile(r'\b(2[1-9][A-Z]{3,4}\d{3,4}[A-Z]?)\b', re.IGNORECASE)

print("=== ETECH SUB Parsing Test ===")
for idx in range(2, len(df_etech)):
    row = df_etech.iloc[idx]
    if pd.isna(row.iloc[3]):
        continue
    subject_str = str(row.iloc[3]).strip()
    m = code_pattern.search(subject_str)
    code_found = m.group(1) if m else "NOT FOUND"
    print(f"Row {idx:2d} | Original: '{subject_str}' -> Extracted Code: '{code_found}'")

print("\n=== SUB LIST Parsing Test ===")
for idx in range(2, len(df_sub)):
    row = df_sub.iloc[idx]
    if pd.isna(row.iloc[3]):
        continue
    subject_str = str(row.iloc[3]).strip()
    m = code_pattern.search(subject_str)
    code_found = m.group(1) if m else "NOT FOUND"
    if code_found == "NOT FOUND":
        print(f"Row {idx:2d} | Code field: '{subject_str}' -> Extracted Code: '{code_found}'")
