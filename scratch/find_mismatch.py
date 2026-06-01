import os
import sys
import json
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from render_project_timetables import load_json_academic_profile
from scheduler.normalization.graph_converter import GraphConverter
from backend.config import config
json_path = config.get_academic_profile_path()
subjects, faculties, rooms, sections, calendar, cohort_groups, shared_blocks, sync_clusters, elective_groups, section_home_rooms = load_json_academic_profile(json_path)

graph_data = GraphConverter.convert_to_graph(
    sections=sections,
    subjects=subjects,
    faculties=faculties,
    rooms=rooms,
    cohort_groups=cohort_groups,
    shared_blocks=shared_blocks,
    elective_groups=elective_groups
)
instances_graph = graph_data["instances"]
graph_instance_ids = {inst.id for inst in instances_graph}

saved_assignments_path = config.get_saved_assignments_path()
with open(saved_assignments_path, "r", encoding="utf-8") as f:
    saved_data = json.load(f)
saved_instance_ids = set(saved_data.keys())

missing_in_saved = graph_instance_ids - saved_instance_ids
extra_in_saved = saved_instance_ids - graph_instance_ids

print("Graph instance count:", len(graph_instance_ids))
print("Saved instance count:", len(saved_instance_ids))

print("\n--- Mismatches ---")
print("Missing in saved (exist in graph but not in saved_assignments, count={}):".format(len(missing_in_saved)))
print(sorted(list(missing_in_saved)))
print("Extra in saved (exist in saved_assignments but not in graph, count={}):".format(len(extra_in_saved)))
print(sorted(list(extra_in_saved)))




