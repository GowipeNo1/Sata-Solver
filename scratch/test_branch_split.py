import pandas as pd

excel_path = r"f:\Desktop\Sata Solver\Faculty Subject (1) (1).xlsx"
xl = pd.ExcelFile(excel_path)
df_etech = xl.parse("ETECH SUB")
df_sub = xl.parse("SUB LIST")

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

print("=== Testing Split & Normalise ===")
for sheet_name in ["ETECH SUB", "SUB LIST"]:
    print(f"\nSheet: {sheet_name}")
    df = xl.parse(sheet_name)
    seen_raw = set()
    for idx in range(2, len(df)):
        row = df.iloc[idx]
        if pd.isna(row.iloc[2]):
            continue
        raw = str(row.iloc[2]).strip()
        if raw in seen_raw:
            continue
        seen_raw.add(raw)
        parsed = split_and_normalise_branches(raw)
        print(f"  '{raw}' -> {parsed}")
