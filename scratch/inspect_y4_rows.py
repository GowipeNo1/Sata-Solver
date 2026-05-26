import pandas as pd
import sys
import os

sys.path.insert(0, os.path.abspath("."))
from render_project_timetables import extract_subject_code, clean_subject_name, get_year_prefix, split_and_normalise_branches, get_joint_sections

excel_path = r"f:\Desktop\Sata Solver\Faculty Subject (1) (1).xlsx"
xl = pd.ExcelFile(excel_path)

for sheet in ["ETECH SUB", "SUB LIST"]:
    if sheet not in xl.sheet_names:
        continue
    df = xl.parse(sheet)
    print(f"\n=== Y4 ROWS IN '{sheet}' ===")
    
    header_idx = 0
    for idx, r in df.iterrows():
        if any(str(val).strip().lower() in ["year/sem", "year_sem"] for val in r):
            header_idx = idx
            break
            
    df_clean = df.iloc[header_idx+1:].copy()
    df_clean.columns = [str(x).strip() for x in df.iloc[header_idx]]
    
    sem_col = "Year/Sem"
    branch_col = "DEGREE/ SPECIALIZATION"
    sub_col = "Subject code & Title" if sheet == "ETECH SUB" else "Subject Code"
    sec_col = "No.of Sections"
    
    for idx, row in df_clean.iterrows():
        sem = str(row.get(sem_col, "")).strip()
        if "IV" in sem or "VII" in sem:
            branch = str(row.get(branch_col, "")).strip()
            sub_val = str(row.get(sub_col, "")).strip()
            sec_num = str(row.get(sec_col, "")).strip()
            print(f"Row {idx}: Sem={sem} | Branch={branch} | Sub={sub_val} | Sections={sec_num}")
