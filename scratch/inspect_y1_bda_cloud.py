import os
import sys

sys.path.insert(0, os.path.abspath("."))

from render_project_timetables import load_srm_excel_profile

excel_path = r"f:\Desktop\Sata Solver\Faculty Subject (1) (1).xlsx"
subjects, faculties, rooms, sections, calendar, cohort_groups, shared_blocks, _, elective_groups, section_home_rooms = load_srm_excel_profile(excel_path)

print("=== Y1 Sections ===")
for sec in sorted(sections, key=lambda s: s.id):
    if "Y1" in sec.id and ("BDA" in sec.id or "Cloud" in sec.id):
        print(f"Section: {sec.id} | Core Subjects count: {len(sec.core_subject_ids)}")
        print(f"  Subjects: {sorted(sec.core_subject_ids)}")

print("\n=== Y1 Cohorts ===")
for cg in cohort_groups:
    if "Y1" in cg.id and ("BDA" in cg.id or "Cloud" in cg.id):
        print(f"Cohort ID: {cg.id} | Sections: {cg.section_ids}")

print("\n=== Y1 Elective Groups ===")
for eg in elective_groups:
    if "Y1" in eg.id and ("BDA" in eg.name or "Cloud" in eg.name):
        print(f"ElectiveGroup ID: {eg.id} | Name: {eg.name}")
        print(f"  Subject IDs: {eg.subject_ids}")
