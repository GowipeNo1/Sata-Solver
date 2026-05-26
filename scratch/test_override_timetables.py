import sys
import os
import pandas as pd

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from render_project_timetables import clean_name, clean_faculty_name, extract_subject_code, clean_subject_name, get_year_prefix, split_and_normalise_branches, get_joint_sections

excel_path = r"f:\Desktop\Sata Solver\Faculty Subject (1) (1).xlsx"
xl = pd.ExcelFile(excel_path)
df_etech = xl.parse("ETECH SUB")
df_sub = xl.parse("SUB LIST")

# Collect active sections first
etech_sections = set()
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
        
    _sec_letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    sec_numbers = [_sec_letters[i] for i in range(num_sec)] if num_sec > 1 else ["A"]
    for sn in sec_numbers:
        sec_ids = get_joint_sections(year_prefix, branches, sn)
        etech_sections.update(sec_ids)

def get_active_section_letters(year_prefix: str, branch: str) -> list[str]:
    letters = []
    for l in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
        sec_id = f"{year_prefix}_{branch}-Sec-{l}"
        if sec_id in etech_sections:
            letters.append(l)
    return letters if letters else ["A"]

# Test expansion on Ms. Kavitha row
print("=== TESTING ACTIVE LETTERS ===")
print(f"Y3 B.Tech-AIML: {get_active_section_letters('Y3', 'B.Tech-AIML')}")
print(f"Y2 B.Tech-CSBS: {get_active_section_letters('Y2', 'B.Tech-CSBS')}")
print(f"Y4 B.Tech-AIML: {get_active_section_letters('Y4', 'B.Tech-AIML')}")
