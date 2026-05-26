import pandas as pd
excel_path = r"f:\Desktop\Sata Solver\Faculty Subject (1) (1).xlsx"
xl = pd.ExcelFile(excel_path)
df_etech = xl.parse("ETECH SUB")
df_sub = xl.parse("SUB LIST")

print("=== ETECH SUB rows with LCA/Language ===")
for idx in range(2, len(df_etech)):
    row = df_etech.iloc[idx]
    sub = str(row.iloc[3]).strip() if not pd.isna(row.iloc[3]) else ""
    if "LCA" in sub or "French" in sub or "German" in sub or "Japanese" in sub:
        print(f"Row {idx}: Sem={row.iloc[1]}, Branch='{row.iloc[2]}', Sub='{row.iloc[3]}', Secs={row.iloc[4]}")

print("\n=== SUB LIST rows with LCA/Language ===")
for idx in range(2, len(df_sub)):
    row = df_sub.iloc[idx]
    code = str(row.iloc[3]).strip() if not pd.isna(row.iloc[3]) else ""
    name = str(row.iloc[4]).strip() if not pd.isna(row.iloc[4]) else ""
    if "LCA" in code or "LCA" in name or "French" in name or "German" in name or "Japanese" in name:
        print(f"Row {idx}: Sem={row.iloc[1]}, Branch='{row.iloc[2]}', Code='{row.iloc[3]}', Name='{row.iloc[4]}', Secs={row.iloc[5]}")
