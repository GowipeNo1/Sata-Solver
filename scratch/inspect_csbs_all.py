import pandas as pd
excel_path = r"f:\Desktop\Sata Solver\Faculty Subject (1) (1).xlsx"
xl = pd.ExcelFile(excel_path)
df_etech = xl.parse("ETECH SUB")
df_sub = xl.parse("SUB LIST")

print("=== ETECH SUB rows with CSBS ===")
for idx in range(2, len(df_etech)):
    row = df_etech.iloc[idx]
    branch = str(row.iloc[2]).strip() if not pd.isna(row.iloc[2]) else ""
    if "CSBS" in branch:
        print(f"Row {idx}: Sem={row.iloc[1]}, Branch='{row.iloc[2]}', Sub='{row.iloc[3]}', Secs={row.iloc[4]}")

print("\n=== SUB LIST rows with CSBS ===")
for idx in range(2, len(df_sub)):
    row = df_sub.iloc[idx]
    branch = str(row.iloc[2]).strip() if not pd.isna(row.iloc[2]) else ""
    if "CSBS" in branch:
        print(f"Row {idx}: Sem={row.iloc[1]}, Branch='{row.iloc[2]}', Code='{row.iloc[3]}', Name='{row.iloc[4]}', Secs={row.iloc[5]}")
