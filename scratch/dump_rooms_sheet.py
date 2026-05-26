import pandas as pd
excel_path = r"f:\Desktop\Sata Solver\Faculty Subject (1) (1).xlsx"
xl = pd.ExcelFile(excel_path)
df_rooms = xl.parse("rooms", header=None)

for idx, row in df_rooms.iterrows():
    print(f"Row {idx}: {list(row.values)}")
