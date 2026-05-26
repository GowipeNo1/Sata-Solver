import pandas as pd
excel_path = r"f:\Desktop\Sata Solver\Faculty Subject (1) (1).xlsx"
xl = pd.ExcelFile(excel_path)

df_etech = xl.parse("ETECH SUB")
df_sub = xl.parse("SUB LIST")

print("=== Raw branches in ETECH SUB ===")
etech_branches = set()
for idx in range(2, len(df_etech)):
    row = df_etech.iloc[idx]
    if pd.isna(row.iloc[2]):
        continue
    etech_branches.add(str(row.iloc[2]).strip())
for b in sorted(list(etech_branches)):
    print(f"  '{b}'")

print("\n=== Raw branches in SUB LIST ===")
sub_branches = set()
for idx in range(2, len(df_sub)):
    row = df_sub.iloc[idx]
    if pd.isna(row.iloc[2]):
        continue
    sub_branches.add(str(row.iloc[2]).strip())
for b in sorted(list(sub_branches)):
    print(f"  '{b}'")
