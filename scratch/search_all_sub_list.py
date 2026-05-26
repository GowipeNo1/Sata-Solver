import pandas as pd

excel_path = r"f:\Desktop\Sata Solver\Faculty Subject (1) (1).xlsx"
xl = pd.ExcelFile(excel_path)
df_sub = xl.parse("SUB LIST")

print("=== SEARCHING 21CSE326T AND 21CSE375T IN SUB LIST ===")
for idx, r in df_sub.iterrows():
    for val in r:
        if "21CSE326T" in str(val) or "21CSE375T" in str(val):
            print(f"Row {idx}: {list(r)}")
            break
