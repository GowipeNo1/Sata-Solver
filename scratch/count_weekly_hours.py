import pandas as pd
import sys
import os

sys.path.insert(0, os.path.abspath("."))
from render_project_timetables import load_srm_excel_profile

excel_path = r"f:\Desktop\Sata Solver\Faculty Subject (1) (1).xlsx"
subjects, faculties, rooms, sections, calendar, cohort_groups, shared_blocks, sync_clusters, elective_groups, section_home_rooms = load_srm_excel_profile(excel_path)

print("=== SECTION WEEKLY HOURS ===")
for sec in sections:
    total_hours = 0
    for sub_id in sec.core_subject_ids:
        # find subject
        sub = next((s for s in subjects if s.id == sub_id), None)
        if sub:
            total_hours += sub.weekly_hours
    print(f"Section: {sec.id} | Total weekly hours: {total_hours} | Home Room: {section_home_rooms.get(sec.id)}")
