import pandas as pd

excel_path = r"f:\Desktop\Sata Solver\Faculty Subject (1) (1).xlsx"
xl = pd.ExcelFile(excel_path)

for sheet in ["ETECH SUB", "SUB LIST"]:
    if sheet in xl.sheet_names:
        df = xl.parse(sheet)
        print(f"\n=== Sheet: {sheet} ===")
        print("Columns:")
        for idx, col in enumerate(df.columns):
            print(f"  Col {idx}: {col}")
        print("Row 0:", list(df.iloc[0]))
        print("Row 1:", list(df.iloc[1]))
        print("Row 2:", list(df.iloc[2]))
