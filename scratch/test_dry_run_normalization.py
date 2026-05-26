import os
import sys

sys.path.insert(0, os.path.abspath("."))

# We will temporarily define normalisation rules to dry-run
def dry_run_split_and_normalise_branches(branch_raw: str, year_prefix: str) -> list[str]:
    branch_raw_upper = branch_raw.upper()
    if year_prefix == "Y1":
        if "BDA" in branch_raw_upper or "CLOUD" in branch_raw_upper or "CC" in branch_raw_upper:
            return ["B.Tech-BDA & Cloud Computing"]
    elif year_prefix == "Y2":
        if "CSBS" in branch_raw_upper or "AIML" in branch_raw_upper:
            return ["B.Tech-AIML & CSBS"]
        if "BDA" in branch_raw_upper or "CS" in branch_raw_upper:
            return ["B.Tech-BDA & CS"]
    elif year_prefix == "Y3":
        if "BDA" in branch_raw_upper or "CS" in branch_raw_upper:
            return ["B.Tech-BDA & CS"]
            
    # Default split logic
    cleaned = branch_raw.replace("&", ",").replace(" and ", ",")
    parts = [p.strip() for p in cleaned.split(",") if p.strip()]
    has_btech = any(p.upper().startswith("B.TECH") for p in parts)
    
    import render_project_timetables
    normalized_parts = []
    for p in parts:
        if has_btech and not p.upper().startswith("B.TECH") and not p.upper().startswith("M.TECH"):
            p_full = f"B.Tech-{p}"
        else:
            p_full = p
        norm = render_project_timetables.normalise_branch_name(p_full)
        normalized_parts.append(norm)
    return normalized_parts

# Let's run a test parsing of targeting rows
import pandas as pd
excel_path = r"f:\Desktop\Sata Solver\Faculty Subject (1) (1).xlsx"
xl = pd.ExcelFile(excel_path)
df_sub = xl.parse("SUB LIST")

print("=== Dry-run mapping of SUB LIST rows ===")
for idx, row in df_sub.iterrows():
    if pd.isna(row.iloc[1]) or str(row.iloc[1]).strip().lower() in ["nan", "total", "year/sem"]:
        continue
    sem = str(row.iloc[1]).strip()
    branch = str(row.iloc[2]).strip()
    sub_code = str(row.iloc[3]).strip().upper()
    
    from render_project_timetables import get_year_prefix
    year_prefix = get_year_prefix(sem)
    
    if year_prefix in ["Y1", "Y2", "Y3"]:
        branch_upper = branch.upper()
        if any(x in branch_upper for x in ["AIML", "CSBS", "CS", "BDA", "CLOUD", "CC"]):
            mapped = dry_run_split_and_normalise_branches(branch, year_prefix)
            print(f"Row {idx} ({year_prefix}): '{branch}' -> {mapped} (Subject={sub_code})")
