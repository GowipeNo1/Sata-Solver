import os
import sys
import pandas as pd

sys.path.insert(0, os.path.abspath("."))

from render_project_timetables import load_srm_excel_profile, extract_subject_code, clean_subject_name, get_year_prefix, split_and_normalise_branches, get_joint_sections

excel_path = r"f:\Desktop\Sata Solver\Faculty Subject (1) (1).xlsx"
xl = pd.ExcelFile(excel_path)
df_sub = xl.parse("SUB LIST")
df_etech = xl.parse("ETECH SUB")

print("--- SUB LIST rows for 26CSE1001J ---")
for idx, row in df_sub.iterrows():
    if pd.isna(row.iloc[1]) or str(row.iloc[1]).strip().lower() in ["nan", "total", "year/sem"]:
        continue
    sub_code = str(row.iloc[3]).strip().upper()
    if "26CSE1001J" in sub_code:
        print(f"Row {idx}: Sem={row.iloc[1]} | Branch={row.iloc[2]} | Code={sub_code} | Sections={row.iloc[5]} | Credit={row.iloc[7]}")

print("\n--- ETECH SUB rows for 26CSE1001J ---")
for idx, row in df_etech.iterrows():
    if pd.isna(row.iloc[1]) or str(row.iloc[1]).strip().lower() in ["nan", "total", "year/sem"]:
        continue
    sub_str = str(row.iloc[3]).strip()
    if "26CSE1001J" in sub_str:
        print(f"Row {idx}: Sem={row.iloc[1]} | Branch={row.iloc[2]} | Sub={sub_str} | Sections={row.iloc[4]} | Credit={row.iloc[6]}")
