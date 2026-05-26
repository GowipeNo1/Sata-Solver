import pandas as pd
excel_path = r"f:\Desktop\Sata Solver\Faculty Subject (1) (1).xlsx"
xl = pd.ExcelFile(excel_path)
df = xl.parse("ETECH SUB")

def parse_subject_code_and_name(subject_str: str) -> tuple[str, str]:
    subject_str = subject_str.replace("–", "-")
    if "-" in subject_str:
        parts = subject_str.split("-", 1)
        return parts[0].strip(), parts[1].strip()
    return subject_str.strip()[:9], subject_str.strip()

header_idx = 1
for idx in range(header_idx + 1, len(df)):
    row = df.iloc[idx]
    if pd.isna(row.iloc[1]) or str(row.iloc[1]).strip().lower() in ["nan", "total", "year/sem"]:
        continue
    if pd.isna(row.iloc[3]) or str(row.iloc[3]).strip().lower() in ["nan", ""]:
        continue
    subject_str = str(row.iloc[3]).strip()
    code, name = parse_subject_code_and_name(subject_str)
    print(f"Row {idx:2d} | Original: '{subject_str}'")
    print(f"       | Parsed: Code='{code}', Name='{name}'")
