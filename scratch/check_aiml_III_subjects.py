import pandas as pd

excel_path = r"f:\Desktop\Sata Solver\Faculty Subject (1) (1).xlsx"
xl = pd.ExcelFile(excel_path)
df_etech = xl.parse("ETECH SUB")
df_sub = xl.parse("SUB LIST")

codes = ["21CSE326T", "21CSE375T", "21EEO302T"]
print("=== ETECH SUB ROWS ===")
for idx, r in df_etech.iterrows():
    val = str(r.iloc[3])
    if any(c in val for c in codes):
        print(f"Row {idx}: {list(r)}")

print("\n=== SUB LIST ROWS ===")
for idx, r in df_sub.iterrows():
    val = str(r.iloc[3])
    if any(c in val for c in codes):
        print(f"Row {idx}: {list(r)}")
