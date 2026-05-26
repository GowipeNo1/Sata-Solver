import pandas as pd
import sys
import os

sys.path.insert(0, os.path.abspath("."))
from render_project_timetables import load_srm_excel_profile

excel_path = r"f:\Desktop\Sata Solver\Faculty Subject (1) (1).xlsx"

# Let's read the rooms sheet directly to build the raw mapping
rooms_df = pd.read_excel(excel_path, sheet_name="rooms", header=None)
from render_project_timetables import build_section_home_rooms, _normalise_branch, normalise_branch_name, _YEAR_ROMAN

raw_mapping = {}
for _, row in rooms_df.iterrows():
    year_raw = row.iloc[0]
    branch_raw = row.iloc[1]
    room_id = row.iloc[2]
    if pd.isna(room_id) or pd.isna(branch_raw) or str(branch_raw).upper() == "ELECTIVE":
        continue
    year_prefix = _YEAR_ROMAN.get(str(year_raw).strip().upper()) if not pd.isna(year_raw) else None
    if not year_prefix:
        continue
    token, sec_letter = _normalise_branch(branch_raw, year_prefix)
    if sec_letter is None:
        sec_letter = "A"
    sec_id = f"{year_prefix}_{token}-Sec-{sec_letter}"
    raw_mapping[sec_id] = str(room_id).strip()

# Now load subjects and sections using load_srm_excel_profile
subjects, faculties, rooms, sections, calendar, cohort_groups, shared_blocks, sync_clusters, elective_groups, deduplicated_rooms = load_srm_excel_profile(excel_path)

room_pinned_hours = {}
for sec in sections:
    pref_room = raw_mapping.get(sec.id)
    if not pref_room:
        continue
    for sub_id in sec.core_subject_ids:
        sub = next((s for s in subjects if s.id == sub_id), None)
        if not sub:
            continue
        is_lab = sub.requires_lab
        is_elective = False
        if elective_groups:
            for eg in elective_groups:
                if sub.id in eg.subject_ids:
                    is_elective = True
                    break
        if not is_lab and not is_elective:
            room_pinned_hours[pref_room] = room_pinned_hours.get(pref_room, 0) + sub.weekly_hours

print("=== TRUE ROOM PINNED HOURS WITHOUT DEDUPLICATION ===")
for r_id, hours in sorted(room_pinned_hours.items()):
    print(f"Room: {r_id} | True Pinned hours: {hours}")
