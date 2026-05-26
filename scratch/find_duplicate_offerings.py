import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from render_project_timetables import load_srm_excel_profile

excel_path = r"f:\Desktop\Sata Solver\Faculty Subject (1) (1).xlsx"
subjects, faculties, rooms, sections, calendar, cohort_groups, shared_blocks, sync_clusters, elective_groups, section_home_rooms = load_srm_excel_profile(excel_path)

def sub_id_belongs_to_section(sub_id, sec_id, subjects, sections):
    # Find section
    sec = next((s for s in sections if s.id == sec_id), None)
    if sec:
        return sub_id in sec.core_subject_ids
    return False

print("=== CHECKING SECTIONS FOR DUPLICATE COURSE CODES ===")
has_duplicates = False
for sec in sections:
    sec_id = sec.id
    codes = []
    for sub_id in sec.core_subject_ids:
        sub = next((s for s in subjects if s.id == sub_id), None)
        if sub:
            codes.append(sub.code)
    
    # Check for duplicates in codes
    from collections import Counter
    counts = Counter(codes)
    dups = {code: count for code, count in counts.items() if count > 1}
    if dups:
        print(f"Section '{sec_id}' has duplicate course codes:")
        for code, count in dups.items():
            print(f"  Code: {code} (appears {count} times)")
            matching_sub_ids = []
            for sub in subjects:
                if sub.code == code and sub.id in sec.core_subject_ids:
                    matching_sub_ids.append(sub.id)
            print(f"    Subject IDs in this section: {matching_sub_ids}")
        has_duplicates = True

if not has_duplicates:
    print("No duplicate course codes found in any section!")
