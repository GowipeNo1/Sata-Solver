import pandas as pd
excel_path = r"f:\Desktop\Sata Solver\Faculty Subject (1) (1).xlsx"
xl = pd.ExcelFile(excel_path)
df_sub = xl.parse("SUB LIST")

codes = [str(c).strip() for c in df_sub.iloc[:, 3].values if not pd.isna(c)]
for target in ['21CSE321T', '21CSE383T', '21CSE399J', '21CSE548T', '21CSE591T', '21CSE647T']:
    found = [c for c in codes if target.lower() in c.lower()]
    print(f"Target: {target} | Matches found in SUB LIST: {found}")
