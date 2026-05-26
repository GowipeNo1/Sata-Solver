import pandas as pd

excel_path = r"f:\Desktop\Sata Solver\Faculty Subject (1) (1).xlsx"
xl = pd.ExcelFile(excel_path)
print("Sheets in workbook:", xl.sheet_names)

for sheet in ["ETECH SUB", "SUB LIST"]:
    if sheet in xl.sheet_names:
        df = xl.parse(sheet)
        print(f"\n--- Rows in sheet '{sheet}' referencing BDA or Cloud Computing ---")
        for idx, row in df.iterrows():
            branch_val = str(row.iloc[2])
            if any(term in branch_val.upper() for term in ["BDA", "CLOUD", "CC"]):
                sem = row.iloc[1]
                subject = row.iloc[3]
                sec = row.iloc[7]
                print(f"Row {idx}: Sem={sem} | Branch='{branch_val}' | Subject='{subject}' | Sections='{sec}'")
