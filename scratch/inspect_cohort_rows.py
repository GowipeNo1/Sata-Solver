import pandas as pd

excel_path = r"f:\Desktop\Sata Solver\Faculty Subject (1) (1).xlsx"
xl = pd.ExcelFile(excel_path)

for sheet in ["ETECH SUB", "SUB LIST"]:
    if sheet in xl.sheet_names:
        df = xl.parse(sheet)
        print(f"\n=== Sheet: {sheet} ===")
        for idx, row in df.iterrows():
            if pd.isna(row.iloc[1]) or str(row.iloc[1]).strip().lower() in ["nan", "total", "year/sem"]:
                continue
            sem = str(row.iloc[1]).strip()
            branch = str(row.iloc[2]).strip()
            subject = str(row.iloc[3]).strip()
            sections = row.iloc[4] if sheet == "ETECH SUB" else row.iloc[5]
            
            # Match target year-sems
            if sem in ["II/III", "III/V"]:
                branch_upper = branch.upper()
                if any(x in branch_upper for x in ["AIML", "CSBS", "CS", "BDA"]):
                    print(f"Row {idx}: Sem={sem} | Branch='{branch}' | Subject='{subject}' | Sections='{sections}'")
