import pandas as pd

excel_path = r"f:\Desktop\Sata Solver\Faculty Subject (1) (1).xlsx"
xl = pd.ExcelFile(excel_path)

for sheet in ["ETECH SUB", "SUB LIST"]:
    if sheet not in xl.sheet_names:
        continue
    df = xl.parse(sheet)
    print(f"\n=== UNIQUE BRANCHES IN '{sheet}' ===")
    
    header_idx = 0
    for idx, r in df.iterrows():
        if any(str(val).strip().lower() in ["year/sem", "year_sem"] for val in r):
            header_idx = idx
            break
            
    df_clean = df.iloc[header_idx+1:].copy()
    df_clean.columns = [str(x).strip() for x in df.iloc[header_idx]]
    
    sem_col = "Year/Sem"
    branch_col = "DEGREE/ SPECIALIZATION"
    
    if sem_col in df_clean.columns and branch_col in df_clean.columns:
        grouped = df_clean.groupby([sem_col, branch_col]).size().reset_index(name='count')
        for _, row in grouped.iterrows():
            print(f"Sem: {row[sem_col]} | Branch: {row[branch_col]} | Count: {row['count']}")
    else:
        print(f"Could not find Sem or Branch columns. Available columns: {list(df_clean.columns)}")
