import pandas as pd
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from render_project_timetables import clean_name, clean_faculty_name, extract_subject_code, clean_subject_name, get_year_prefix, split_and_normalise_branches

excel_path = r"f:\Desktop\Sata Solver\Faculty Subject (1) (1).xlsx"
xl = pd.ExcelFile(excel_path)
df_etech = xl.parse("ETECH SUB")

max_sections = {}

header_idx_etech = 1
for idx, r in df_etech.iterrows():
    if str(r.iloc[1]).strip().lower() in ["year/sem", "year_sem"]:
        header_idx_etech = idx
        break

for idx in range(header_idx_etech + 1, len(df_etech)):
    row = df_etech.iloc[idx]
    if pd.isna(row.iloc[1]) or str(row.iloc[1]).strip().lower() in ["nan", "total", "year/sem"]:
        continue
    if pd.isna(row.iloc[3]) or str(row.iloc[3]).strip().lower() in ["nan", ""]:
        continue
        
    sem = str(row.iloc[1]).strip()
    branch_raw = str(row.iloc[2]).strip()
    no_sections_val = row.iloc[4]
    
    year_prefix = get_year_prefix(sem)
    branches = split_and_normalise_branches(branch_raw, year_prefix)
    
    try:
        num_sec = int(float(no_sections_val))
    except:
        num_sec = 1
        
    for b in branches:
        max_sections[(year_prefix, b)] = max(max_sections.get((year_prefix, b), 1), num_sec)

print("=== MAX SECTIONS BY BRANCH ===")
for k, v in sorted(max_sections.items()):
    print(f"{k}: {v}")
