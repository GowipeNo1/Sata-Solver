import pandas as pd
excel_path = r"f:\Desktop\Sata Solver\Faculty Subject (1) (1).xlsx"
xl = pd.ExcelFile(excel_path)
df_etech = xl.parse("ETECH SUB")

print("=== ETECH SUB rows for II/III ===")
for idx in range(2, len(df_etech)):
    row = df_etech.iloc[idx]
    sem = str(row.iloc[1]).strip() if not pd.isna(row.iloc[1]) else ""
    if "II/III" in sem or "II/3" in sem or sem == "II/III":
        print(f"Row {idx}: Sem={row.iloc[1]}, Branch='{row.iloc[2]}', Sub='{row.iloc[3]}', Secs={row.iloc[4]}, Fac1='{row.iloc[8]}', Fac2='{row.iloc[9]}', Fac3='{row.iloc[10]}'")
