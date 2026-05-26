import pandas as pd
excel_path = r"f:\Desktop\Sata Solver\Faculty Subject (1) (1).xlsx"
xl = pd.ExcelFile(excel_path)
df_etech = xl.parse("ETECH SUB")
df_sub = xl.parse("SUB LIST")

def get_code(subject_str):
    subject_str = str(subject_str).replace("–", "-")
    if "-" in subject_str:
        return subject_str.split("-", 1)[0].strip()
    return subject_str.strip()[:9]

etech_courses = []
for idx in range(2, len(df_etech)):
    row = df_etech.iloc[idx]
    if pd.isna(row.iloc[1]) or str(row.iloc[1]).strip().lower() in ["nan", "total", "year/sem"]:
        continue
    if pd.isna(row.iloc[3]) or str(row.iloc[3]).strip().lower() in ["nan", ""]:
        continue
    code = get_code(row.iloc[3])
    branch = str(row.iloc[2]).strip()
    etech_courses.append((code, branch))

sub_courses = []
for idx in range(2, len(df_sub)):
    row = df_sub.iloc[idx]
    if pd.isna(row.iloc[1]) or str(row.iloc[1]).strip().lower() in ["nan", "total", "year/sem"]:
        continue
    if pd.isna(row.iloc[3]) or str(row.iloc[3]).strip().lower() in ["nan", ""]:
        continue
    code = str(row.iloc[3]).strip()
    branch = str(row.iloc[2]).strip()
    sub_courses.append((code, branch))

print(f"ETECH course mappings count: {len(etech_courses)}")
print(f"SUB LIST course mappings count: {len(sub_courses)}")

etech_set = set(etech_courses)
sub_set = set(sub_courses)

only_etech = etech_set - sub_set
only_sub = sub_set - etech_set

print(f"\nOnly in ETECH ({len(only_etech)}):")
for item in sorted(list(only_etech))[:15]:
    print(item)

print(f"\nOnly in SUB LIST ({len(only_sub)}):")
for item in sorted(list(only_sub))[:15]:
    print(item)
