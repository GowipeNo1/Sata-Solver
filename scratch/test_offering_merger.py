import re
import pandas as pd

excel_path = r"f:\Desktop\Sata Solver\Faculty Subject (1) (1).xlsx"
xl = pd.ExcelFile(excel_path)
df_etech = xl.parse("ETECH SUB")
df_sub = xl.parse("SUB LIST")

SUBJECT_CODE_RE = re.compile(r'\b(2[1-9][A-Z]{3,4}\d{3,4}[A-Z]?)\b', re.IGNORECASE)

def extract_subject_code(subject_str: str) -> str:
    m = SUBJECT_CODE_RE.search(subject_str)
    if m:
        return m.group(1).upper()
    # Fallback to split-by-hyphen
    subject_str = subject_str.replace("–", "-")
    if "-" in subject_str:
        return subject_str.split("-", 1)[0].strip()
    return subject_str.strip()[:9]

def clean_subject_name(subject_str: str, code: str) -> str:
    subject_str = subject_str.replace("–", "-")
    # If the code is in the string, strip everything before it and the code itself
    code_idx = subject_str.upper().find(code.upper())
    if code_idx != -1:
        # Strip code and anything before it
        name_part = subject_str[code_idx + len(code):].strip()
    else:
        if "-" in subject_str:
            name_part = subject_str.split("-", 1)[1].strip()
        else:
            name_part = subject_str
            
    # Clean up leading hyphens, spaces, or PE prefixes
    name_part = name_part.strip("-").strip()
    return name_part

def clean_faculty_name(val):
    if pd.isna(val) or str(val).strip().lower() in ["nan", "none", "", "la", "nf"]:
        return None
    try:
        float(str(val).strip())
        return None
    except ValueError:
        pass
    return str(val).strip()

def normalise_branch_name(branch_str: str) -> str:
    b = branch_str.strip()
    b_upper = b.upper()
    if b_upper in ["CS", "B.TECH-CS", "B.TECH CSE", "B.TECH. CSE", "B.TECH CSE (CS)", "B.TECH. CSE (CS)", "B.TECH. CSE(CS)", "CSE (CS)", "CSE(CS)", "B.TECH CSE(CS)"]:
        return "B.Tech-CS"
    if b_upper in ["AIML", "B.TECH-AIML", "B.TECH CSE (AIML)", "B.TECH. CSE (AIML)", "B.TECH. CSE(AIML)", "B.TECH CSE(AIML)"]:
        return "B.Tech-AIML"
    if b_upper in ["BDA", "B.TECH-BDA", "B.TECH CSE (BDA)", "B.TECH. CSE (BDA)", "B.TECH. CSE(BDA)", "B.TECH CSE(BDA)", "B.TECH. BDA", "B.TECH CSE (BDS)", "B.TECH. CSE (BDS)"]:
        return "B.Tech-BDA"
    if b_upper in ["CSBS", "B.TECH-CSBS", "B.TECH CSBS", "B.TECH. CSBS", "B.TECH CSE (CSBS)", "B.TECH. CSE (CSBS)"]:
        return "B.Tech-CSBS"
    if b_upper in ["AI", "B.TECH-AI", "B.TECH. AI"]:
        return "B.Tech-AI"
    if b_upper in ["CLOUD COMPUTING", "B.TECH-CLOUD COMPUTING", "B.TECH. (CC)", "B.TECH (CC)", "B.TECH CC", "B.TECH. CC"]:
        return "Cloud Computing"
    if b_upper in ["M.TECH", "M.TECH.", "M.TECH CSE(AIML)", "M.TECH. CSE(AIML)", "M.TECH CSE (AIML)", "M.TECH. CSE (AIML)", "M TECH CSE(AIML)"]:
        return "M.Tech"
    return b

def split_and_normalise_branches(branch_raw: str) -> list[str]:
    cleaned = branch_raw.replace("&", ",").replace(" and ", ",")
    parts = [p.strip() for p in cleaned.split(",") if p.strip()]
    has_btech = any(p.upper().startswith("B.TECH") for p in parts)
    
    normalized_parts = []
    for p in parts:
        if has_btech and not p.upper().startswith("B.TECH") and not p.upper().startswith("M.TECH"):
            p_full = f"B.Tech-{p}"
        else:
            p_full = p
        norm = normalise_branch_name(p_full)
        normalized_parts.append(norm)
    return normalized_parts

def get_year_prefix(sem_str):
    sem_str = str(sem_str).strip()
    if sem_str == "I/I":
        return "Y1"
    elif sem_str == "II/III":
        return "Y2"
    elif sem_str == "III/V":
        return "Y3"
    elif sem_str == "IV/VII":
        return "Y4"
    return sem_str.replace("/", "_")

# Map of (code, sec_ids) -> offering dict
offerings = {}

print("=== Parsing ETECH SUB ===")
header_idx_etech = 1
for idx in range(header_idx_etech + 1, len(df_etech)):
    row = df_etech.iloc[idx]
    if pd.isna(row.iloc[1]) or str(row.iloc[1]).strip().lower() in ["nan", "total", "year/sem"]:
        continue
    if pd.isna(row.iloc[3]) or str(row.iloc[3]).strip().lower() in ["nan", ""]:
        continue
        
    sem = str(row.iloc[1]).strip()
    branch_raw = str(row.iloc[2]).strip()
    subject_str = str(row.iloc[3]).strip()
    no_sections_val = row.iloc[4]
    dept = str(row.iloc[5]).strip()
    weekly_hours_val = row.iloc[6]
    
    fac1 = clean_faculty_name(row.iloc[8])
    fac2 = clean_faculty_name(row.iloc[9])
    fac3 = clean_faculty_name(row.iloc[10])
    fac_list = [f for f in [fac1, fac2, fac3] if f]
    
    code = extract_subject_code(subject_str)
    name = clean_subject_name(subject_str, code)
    year_prefix = get_year_prefix(sem)
    branches = split_and_normalise_branches(branch_raw)
    
    try:
        num_sec = int(float(no_sections_val))
    except:
        num_sec = 1
        
    _sec_letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    sec_numbers = [_sec_letters[i] for i in range(num_sec)] if num_sec > 1 else ["A"]
    
    for sn in sec_numbers:
        sec_ids = frozenset(f"{year_prefix}_{b}-Sec-{sn}" for b in branches)
        key = (code, sec_ids)
        
        offerings[key] = {
            'code': code,
            'name': name,
            'year_prefix': year_prefix,
            'branches': branches,
            'section_letter': sn,
            'sec_ids': sec_ids,
            'faculties': fac_list,
            'weekly_hours': int(float(weekly_hours_val)) if not pd.isna(weekly_hours_val) else 3,
            'dept': dept,
            'source': 'etech'
        }

print(f"Parsed {len(offerings)} offerings from ETECH SUB.")

print("\n=== Parsing SUB LIST ===")
header_idx_sub = 1
for idx in range(header_idx_sub + 1, len(df_sub)):
    row = df_sub.iloc[idx]
    if pd.isna(row.iloc[1]) or str(row.iloc[1]).strip().lower() in ["nan", "total", "year/sem"]:
        continue
    if pd.isna(row.iloc[3]) or str(row.iloc[3]).strip().lower() in ["nan", ""]:
        continue
        
    sem = str(row.iloc[1]).strip()
    branch_raw = str(row.iloc[2]).strip()
    sub_code = str(row.iloc[3]).strip().upper()
    sub_name = str(row.iloc[4]).strip()
    no_sections_val = row.iloc[5]
    dept = str(row.iloc[6]).strip() if not pd.isna(row.iloc[6]) else "Engineering"
    weekly_hours_val = row.iloc[7]
    
    year_prefix = get_year_prefix(sem)
    branches = split_and_normalise_branches(branch_raw)
    
    try:
        num_sec = int(float(no_sections_val))
    except:
        num_sec = 1
        
    _sec_letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    sec_numbers = [_sec_letters[i] for i in range(num_sec)] if num_sec > 1 else ["A"]
    
    for sn in sec_numbers:
        sec_ids = frozenset(f"{year_prefix}_{b}-Sec-{sn}" for b in branches)
        key = (sub_code, sec_ids)
        
        if key in offerings:
            # Merge: use cleaner name from sub_list
            offerings[key]['name'] = sub_name
            # If hours differ, update
            try:
                offerings[key]['weekly_hours'] = int(float(weekly_hours_val))
            except:
                pass
            # Update source to merged
            offerings[key]['source'] = 'merged'
        else:
            offerings[key] = {
                'code': sub_code,
                'name': sub_name,
                'year_prefix': year_prefix,
                'branches': branches,
                'section_letter': sn,
                'sec_ids': sec_ids,
                'faculties': [],
                'weekly_hours': int(float(weekly_hours_val)) if not pd.isna(weekly_hours_val) else 3,
                'dept': dept,
                'source': 'sub_list'
            }

print(f"Total merged offerings: {len(offerings)}")

# Print summary statistics
sources = {}
for o in offerings.values():
    s = o['source']
    sources[s] = sources.get(s, 0) + 1
print("Offerings by source:", sources)

sections_all = set()
for o in offerings.values():
    sections_all.update(o['sec_ids'])
print(f"Total unique sections across all offerings: {len(sections_all)}")
for s in sorted(list(sections_all))[:10]:
    print(f"  {s}")
