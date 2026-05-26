import pandas as pd

excel_path = r"f:\Desktop\Sata Solver\Faculty Subject (1) (1).xlsx"
xl = pd.ExcelFile(excel_path)
df_sub = xl.parse("SUB LIST")

print("=== SUB LIST ROWS FOR PE-II ===")
for idx, r in df_sub.iterrows():
    sem = str(r.iloc[1]).strip()
    branch = str(r.iloc[2]).strip()
    code = str(r.iloc[3]).strip()
    if "III" in sem and "AIML" in branch:
        print(f"Row {idx}: {list(r)}")
