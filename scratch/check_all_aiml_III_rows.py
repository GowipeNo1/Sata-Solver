import pandas as pd

excel_path = r"f:\Desktop\Sata Solver\Faculty Subject (1) (1).xlsx"
xl = pd.ExcelFile(excel_path)
df_etech = xl.parse("ETECH SUB")

print("=== ALL III YEAR AIML ROWS IN ETECH SUB ===")
for idx, r in df_etech.iterrows():
    sem = str(r.iloc[1]).strip()
    branch = str(r.iloc[2]).strip()
    if "III" in sem and "AIML" in branch:
        print(f"Row {idx}: {list(r)}")
