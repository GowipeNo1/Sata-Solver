import os
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from render_project_timetables import load_srm_excel_profile

excel_path = r"f:\Desktop\Sata Solver\Faculty Subject (1) (1).xlsx"
subjects, faculties, rooms, sections, calendar, cohort_groups, shared_blocks, sync_clusters, elective_groups, section_home_rooms = load_srm_excel_profile(excel_path)

print("=== LCA Subjects ===")
for sub in subjects:
    if "LCA" in sub.code:
        print(f"ID: {sub.id}, Code: {sub.code}, Name: {sub.name}, Type: {sub.type}, SyncGroup: {sub.sync_group}, WeeklyHours: {sub.weekly_hours}")
