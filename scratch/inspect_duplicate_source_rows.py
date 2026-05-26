import pandas as pd

excel_path = r"f:\Desktop\Sata Solver\Faculty Subject (1) (1).xlsx"
xl = pd.ExcelFile(excel_path)
df_etech = xl.parse("ETECH SUB")
df_sub = xl.parse("SUB LIST")

print("=== ETECH SUB ROWS FOR 26CSE1001J ===")
for idx, r in df_etech.iterrows():
    val = str(r.iloc[3])
    if "26CSE1001J" in val:
        print(f"Row {idx}: {list(r)}")

print("\n=== SUB LIST ROWS FOR 26CSE1001J ===")
for idx, r in df_sub.iterrows():
    val = str(r.iloc[3])
    if "26CSE1001J" in val:
        print(f"Row {idx}: {list(r)}")

print("\n=== ETECH SUB ROWS FOR 21CSE421T ===")
for idx, r in df_etech.iterrows():
    val = str(r.iloc[3])
    if "21CSE421T" in val:
        print(f"Row {idx}: {list(r)}")

print("\n=== SUB LIST ROWS FOR 21CSE421T ===")
for idx, r in df_sub.iterrows():
    val = str(r.iloc[3])
    if "21CSE421T" in val:
        print(f"Row {idx}: {list(r)}")
