import pandas as pd
excel_path = r"f:\Desktop\Sata Solver\Faculty Subject (1) (1).xlsx"
xl = pd.ExcelFile(excel_path)

df = xl.parse("ETECH SUB")
etech_codes = set()
for idx, row in df.iterrows():
    if pd.isna(row.iloc[1]) or str(row.iloc[1]).strip().lower() in ["nan", "total", "year/sem"]:
        continue
    if pd.isna(row.iloc[3]) or str(row.iloc[3]).strip().lower() in ["nan", ""]:
        continue
    subject_str = str(row.iloc[3]).strip()
    subject_str = subject_str.replace("–", "-")
    if "-" in subject_str:
        code = subject_str.split("-", 1)[0].strip()
    else:
        code = subject_str.strip()[:9]
    etech_codes.add(code)

print(f"ETECH SUB parsed {len(etech_codes)} unique subject codes.")

sub_list_df = xl.parse("SUB LIST")
header_idx = 1
for idx, r in sub_list_df.iterrows():
    if str(r.iloc[1]).strip().lower() in ["year/sem", "year_sem"]:
        header_idx = idx
        break

sub_list_parsed = []
for idx in range(header_idx + 1, len(sub_list_df)):
    row = sub_list_df.iloc[idx]
    if pd.isna(row.iloc[1]) or str(row.iloc[1]).strip().lower() in ["nan", "total", "year/sem"]:
        continue
    if pd.isna(row.iloc[3]) or str(row.iloc[3]).strip().lower() in ["nan", ""]:
        continue
    sub_code = str(row.iloc[3]).strip()
    sub_name = str(row.iloc[4]).strip()
    sub_list_parsed.append((sub_code, sub_name, row.iloc[6]))

print(f"SUB LIST parsed {len(sub_list_parsed)} rows. Unique subject codes in sub_list: {len(set(c for c, _, _ in sub_list_parsed))}")

# Check which ones are in etech_codes vs not
not_in_etech = [item for item in sub_list_parsed if item[0] not in etech_codes]
print(f"SUB LIST rows not in ETECH: {len(not_in_etech)}")
print("Sample rows not in ETECH:")
for item in not_in_etech[:10]:
    print(item)
