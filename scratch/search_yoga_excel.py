import pandas as pd

excel_path = r"f:\Desktop\Sata Solver\Faculty Subject (1) (1).xlsx"
xl = pd.ExcelFile(excel_path)
df_etech = xl.parse("ETECH SUB")
df_sub = xl.parse("SUB LIST")

print("=== SEARCHING 'YOGA' IN ETECH SUB ===")
for idx, r in df_etech.iterrows():
    for val in r:
        if "yoga" in str(val).lower():
            print(f"Row {idx}: {list(r)}")
            break

print("\n=== SEARCHING 'YOGA' IN SUB LIST ===")
for idx, r in df_sub.iterrows():
    for val in r:
        if "yoga" in str(val).lower():
            print(f"Row {idx}: {list(r)}")
            break
