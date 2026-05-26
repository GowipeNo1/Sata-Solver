import pandas as pd

excel_path = r"f:\Desktop\Sata Solver\Faculty Subject (1) (1).xlsx"
xl = pd.ExcelFile(excel_path)

if "rooms" in xl.sheet_names:
    df = xl.parse("rooms", header=None)
    print("=== ROOMS SHEET ===")
    for idx, row in df.iterrows():
        print(f"Row {idx}: {list(row)}")
else:
    print("No 'rooms' sheet found!")
