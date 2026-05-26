import pandas as pd

excel_path = r"f:\Desktop\Sata Solver\Faculty Subject (1) (1).xlsx"
xl = pd.ExcelFile(excel_path)
df_sub = xl.parse("SUB LIST")

print("Row index | Sem | Branch | Code | Name | No.of Sections (Col 5) | Credit (Col 7)")
for idx in [14, 15, 25, 27, 78, 82, 87, 102, 123, 124, 125, 126, 131, 132, 133, 134]:
    if idx < len(df_sub):
        row = df_sub.iloc[idx]
        print(f"{idx} | {row.iloc[1]} | {row.iloc[2]} | {row.iloc[3]} | {row.iloc[4]} | {row.iloc[5]} | {row.iloc[7]}")
