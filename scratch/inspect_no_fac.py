import pandas as pd
excel_path = r"f:\Desktop\Sata Solver\Faculty Subject (1) (1).xlsx"
xl = pd.ExcelFile(excel_path)
df = xl.parse("ETECH SUB")

def clean_faculty_name(val):
    if pd.isna(val) or str(val).strip().lower() in ["nan", "none", "", "la", "nf"]:
        return None
    try:
        float(str(val).strip())
        return None
    except ValueError:
        pass
    return str(val).strip()

header_idx = 1
for idx in range(header_idx + 1, len(df)):
    row = df.iloc[idx]
    if pd.isna(row.iloc[1]) or str(row.iloc[1]).strip().lower() in ["nan", "total", "year/sem"]:
        continue
    if pd.isna(row.iloc[3]) or str(row.iloc[3]).strip().lower() in ["nan", ""]:
        continue
    subject = str(row.iloc[3]).strip()
    fac1 = clean_faculty_name(row.iloc[8])
    fac2 = clean_faculty_name(row.iloc[9])
    fac3 = clean_faculty_name(row.iloc[10])
    facs = [f for f in [fac1, fac2, fac3] if f]
    if not facs:
        print(f"Row {idx} has NO faculty: {list(row.iloc[[1, 2, 3, 5]].values)}")
