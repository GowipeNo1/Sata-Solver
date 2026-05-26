import pandas as pd
excel_path = r"f:\Desktop\Sata Solver\Faculty Subject (1) (1).xlsx"
xl = pd.ExcelFile(excel_path)

for sheet in ['ETECH SUB', 'SUB LIST']:
    df = xl.parse(sheet)
    print(f"\n=================== Sheet: {sheet} ===================")
    print("Shape:", df.shape)
    # Print the first few non-null rows
    for i in range(min(20, len(df))):
        print(f"Row {i}: {list(df.iloc[i].values)}")
