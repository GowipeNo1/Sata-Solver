import os
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from render_project_timetables import load_srm_excel_profile

excel_path = r"f:\Desktop\Sata Solver\Faculty Subject (1) (1).xlsx"
subjects, faculties, rooms, sections, calendar, cohort_groups, shared_blocks, _, _, section_home_rooms = load_srm_excel_profile(excel_path)

print(f"Total sections loaded: {len(sections)}")
for s in sorted([sec.id for sec in sections]):
    print(f"  {s} -> home room: {section_home_rooms.get(s)}")
