import os
import sys

# Add root folder to python path
sys.path.insert(0, os.path.abspath("."))

from render_project_timetables import load_srm_excel_profile

excel_path = r"f:\Desktop\Sata Solver\Faculty Subject (1) (1).xlsx"
subjects, faculties, rooms, sections, calendar, cohort_groups, shared_blocks, _, elective_groups, section_home_rooms = load_srm_excel_profile(excel_path)

print(f"Total sections parsed: {len(sections)}")
print("\n--- Section IDs ---")
for sec in sorted(sections, key=lambda s: s.id):
    print(f"Section ID: {sec.id} | Name: {sec.name} | Core Subjects count: {len(sec.core_subject_ids)}")
    print(f"  Core Subjects: {sorted(sec.core_subject_ids)}")

print(f"\nTotal CohortGroups parsed: {len(cohort_groups)}")
print("--- CohortGroups ---")
for cg in cohort_groups:
    print(f"Cohort ID: {cg.id} | Name: {cg.name} | Sections: {cg.section_ids}")

print(f"\nTotal ElectiveGroups parsed: {len(elective_groups)}")
print("--- ElectiveGroups ---")
for eg in elective_groups:
    print(f"ElectiveGroup ID: {eg.id} | Name: {eg.name} | Subject IDs: {eg.subject_ids}")
