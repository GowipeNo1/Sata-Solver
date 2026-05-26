import os
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from render_project_timetables import load_srm_excel_profile
from scheduler.variable_generation.manager import VariableGenerationManager
from ortools.sat.python import cp_model

excel_path = r"f:\Desktop\Sata Solver\Faculty Subject (1) (1).xlsx"
subjects, faculties, rooms, sections, calendar, cohort_groups, shared_blocks, sync_clusters, elective_groups, section_home_rooms = load_srm_excel_profile(excel_path)

model = cp_model.CpModel()
manager = VariableGenerationManager(
    model=model,
    calendar=calendar,
    sections=sections,
    subjects=subjects,
    faculties=faculties,
    rooms=rooms,
    cohort_groups=cohort_groups,
    shared_blocks=shared_blocks,
    sync_clusters=sync_clusters,
    elective_groups=elective_groups
)

vars_registry = manager.generate_all_variables()
intervals = vars_registry["intervals"]

print("=== Checking intervals for LCA in Y1 B.Tech-CS Sec A ===")
sec_id = "Y1_B.Tech-CS-Sec-A"
for sub_id, blocks in intervals[sec_id].items():
    if "LCA" in sub_id:
        print(f"\nSubject: {sub_id}")
        for idx, block in enumerate(blocks):
            print(f"  Block {idx}: sync_group={block.get('sync_group')}, start_var={block['start']}, presence_var={block['presence']}")
