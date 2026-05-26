import pandas as pd
excel_path = r"f:\Desktop\Sata Solver\Faculty Subject (1) (1).xlsx"
xl = pd.ExcelFile(excel_path)

df_etech = xl.parse("ETECH SUB")
df_sub = xl.parse("SUB LIST")

print("=== ETECH SUB rows with faculty column info ===")
header_idx_etech = 1
for idx, r in df_etech.iterrows():
    if str(r.iloc[1]).strip().lower() in ["year/sem", "year_sem"]:
        header_idx_etech = idx
        break

etech_records = []
for idx in range(header_idx_etech + 1, len(df_etech)):
    row = df_etech.iloc[idx]
    if pd.isna(row.iloc[1]) or str(row.iloc[1]).strip().lower() in ["nan", "total", "year/sem"]:
        continue
    if pd.isna(row.iloc[3]) or str(row.iloc[3]).strip().lower() in ["nan", ""]:
        continue
    sem = str(row.iloc[1]).strip()
    branch = str(row.iloc[2]).strip()
    subject = str(row.iloc[3]).strip()
    fac1 = row.iloc[8]
    fac2 = row.iloc[9]
    fac3 = row.iloc[10]
    etech_records.append((sem, branch, subject, [fac1, fac2, fac3]))

print(f"Total etech records: {len(etech_records)}")

print("\n=== SUB LIST rows ===")
header_idx_sub = 1
for idx, r in df_sub.iterrows():
    if str(r.iloc[1]).strip().lower() in ["year/sem", "year_sem"]:
        header_idx_sub = idx
        break

sub_records = []
for idx in range(header_idx_sub + 1, len(df_sub)):
    row = df_sub.iloc[idx]
    if pd.isna(row.iloc[1]) or str(row.iloc[1]).strip().lower() in ["nan", "total", "year/sem"]:
        continue
    if pd.isna(row.iloc[3]) or str(row.iloc[3]).strip().lower() in ["nan", ""]:
        continue
    sem = str(row.iloc[1]).strip()
    branch = str(row.iloc[2]).strip()
    sub_code = str(row.iloc[3]).strip()
    sub_name = str(row.iloc[4]).strip()
    sub_records.append((sem, branch, sub_code, sub_name))

print(f"Total sub list records: {len(sub_records)}")

# Let's count how many times a subject code appears in ETECH SUB vs SUB LIST
etech_codes = set()
for _, _, s, _ in etech_records:
    code = s.split("-", 1)[0].strip() if "-" in s else s[:9].strip()
    etech_codes.add(code)

print(f"Unique etech codes: {len(etech_codes)}")

sub_codes = set(r[2] for r in sub_records)
print(f"Unique sub list codes: {len(sub_codes)}")

print("\nAre there any codes in SUB LIST that are also in ETECH SUB?")
overlap = etech_codes.intersection(sub_codes)
print(f"Overlap codes ({len(overlap)}):", overlap)

# Let's see if the branch/section lists are different for these overlapping codes
for code in sorted(list(overlap)):
    print(f"\nSubject: {code}")
    etech_branches = [r[1] for r in etech_records if (r[2].split("-", 1)[0].strip() if "-" in r[2] else r[2][:9].strip()) == code]
    sub_branches = [r[1] for r in sub_records if r[2] == code]
    print(f"  ETECH branches: {etech_branches}")
    print(f"  SUB LIST branches: {sub_branches}")
