import pandas as pd
excel_path = r"f:\Desktop\Sata Solver\Faculty Subject (1) (1).xlsx"
xl = pd.ExcelFile(excel_path)
print("Sheet names:", xl.sheet_names)
for sheet in xl.sheet_names:
    df = xl.parse(sheet)
    print(f"\nSheet '{sheet}' head:")
    print(df.head(5))
