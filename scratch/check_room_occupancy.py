import pandas as pd
import sys
import os

sys.path.insert(0, os.path.abspath("."))
from render_project_timetables import load_srm_excel_profile

excel_path = r"f:\Desktop\Sata Solver\Faculty Subject (1) (1).xlsx"
subjects, faculties, rooms, sections, calendar, cohort_groups, shared_blocks, sync_clusters, elective_groups, section_home_rooms_raw = load_srm_excel_profile(excel_path)

# Let's count how many lecture hours are pinned to each room
room_pinned_hours = {}

# Recreate the mapping without deduplication
# section_home_rooms_raw is already returned by load_srm_excel_profile
for sec in sections:
    pref_room = section_home_rooms_raw.get(sec.id)
    if not pref_room:
        continue
    # Let's find all non-lab, non-elective subjects for this section
    for sub_id in sec.core_subject_ids:
        sub = next((s for s in subjects if s.id == sub_id), None)
        if not sub:
            continue
        
        is_lab = sub.requires_lab
        # check if it is elective
        is_elective = False
        if elective_groups:
            for eg in elective_groups:
                if sub.id in eg.subject_ids:
                    is_elective = True
                    break
        
        # In graph_solver.py:
        # can_pin = (not is_lab) and (event.id not in self._elective_event_ids) and (len(unique_home_rooms) == 1)
        # Here we check if it is pinned to the preferred room
        if not is_lab and not is_elective:
            room_pinned_hours[pref_room] = room_pinned_hours.get(pref_room, 0) + sub.weekly_hours

print("=== ROOM PINNED HOURS WITHOUT DEDUPLICATION ===")
for r_id, hours in sorted(room_pinned_hours.items()):
    print(f"Room: {r_id} | Pinned lecture hours: {hours}")
