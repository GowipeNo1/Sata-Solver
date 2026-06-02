import os
import sys
import json

# Add project root to python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from scheduler.domain_models.institutional_event import InstitutionalEventRegistry, InstitutionalEvent
from scheduler.occupancy.event_occupancy_index import EventOccupancyIndex, EventOccupancyRecord
from render_project_timetables import load_json_academic_profile
from scheduler.normalization.graph_converter import GraphConverter

def print_collisions():
    json_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "../timetables/academic_profile.json"))
    saved_assignments_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "../timetables/saved_assignments.json"))
    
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
    
    events_graph = graph_data["events"]
    instances_graph = graph_data["instances"]
    events_by_id = {e.id: e for e in events_graph}
    instances_by_id = {i.id: i for i in instances_graph}
    
    with open(saved_assignments_path, "r", encoding="utf-8") as f:
        assignments = json.load(f)
        
    registry = InstitutionalEventRegistry()
    for inst_id, assign in assignments.items():
        inst = instances_by_id[inst_id]
        evt_node = events_by_id[inst.parent_event_id]
        
        is_elective = evt_node.id.startswith("elective_evt_") or any(
            x in evt_node.id for x in ["21CSE421T", "21CSE454T", "21CSE420T", "21CSE414T", "21CSE415T"]
        )
        event_def = InstitutionalEvent(
            event_id=inst_id,
            course_code=evt_node.subject_code,
            course_name=evt_node.name,
            participating_cohorts=list(evt_node.required_cohort_ids),
            faculty_ids=list(evt_node.required_faculty_ids),
            duration_slots=inst.duration_periods,
            required_room_type=str(evt_node.required_room_type),
            requires_lab=(evt_node.subject_type == "LAB"),
            session_type="LAB" if evt_node.subject_type == "LAB" else "LECTURE",
            recurrence_pattern=f"OCCURRENCE_{inst.instance_index}",
            metadata={"elective": is_elective or (evt_node.subject_type == "LAB")}
        )
        registry.register(event_def)

    index = EventOccupancyIndex()
    for inst_id, assign in assignments.items():
        evt = registry.get_by_id(inst_id)
        if not evt:
            continue
        record = EventOccupancyRecord(
            event_id=inst_id,
            assigned_timeslot=assign["start_slot"],
            duration_slots=evt.duration_slots,
            assigned_room=assign["room_id"],
            participating_cohorts=evt.participating_cohorts,
            participating_faculty=evt.faculty_ids,
            metadata=evt.metadata
        )
        index.add_record(record)
        
    errors = index.validate_collisions(registry)
    print(f"Total Standard Collisions: {len(errors)}")
    for e in errors:
        print(f" - {e}")

if __name__ == "__main__":
    print_collisions()
