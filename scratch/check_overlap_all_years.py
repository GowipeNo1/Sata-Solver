import os
import sys
import json

# Add project root to python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from scheduler.domain_models.institutional_event import InstitutionalEventRegistry, InstitutionalEvent
from scheduler.occupancy.event_occupancy_index import EventOccupancyIndex, EventOccupancyRecord
from scheduler.occupancy.event_assignment_pipeline import EventAssignmentPipeline
from render_project_timetables import load_json_academic_profile

def check_overlaps():
    json_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "../timetables/academic_profile.json"))
    saved_assignments_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "../timetables/saved_assignments.json"))
    
    print("Loading academic profile...")
    subjects, faculties, rooms, sections, calendar, cohort_groups, shared_blocks, sync_clusters, elective_groups, section_home_rooms = load_json_academic_profile(json_path)
    
    # Map graph nodes
    from scheduler.normalization.graph_converter import GraphConverter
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
    
    print("Loading saved assignments...")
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
        
    # Standard check with bypass
    errors_with_bypass = index.validate_collisions(registry)
    print(f"\nCollisions with bypass (current behavior): {len(errors_with_bypass)}")
    
    # Custom check without bypass
    errors_no_bypass = []
    
    from scheduler.occupancy.cohort_participation_resolver import CohortParticipationResolver

    # 1. Section collision detection
    section_slots = {}
    for record in index.get_all_records():
        for cohort in record.participating_cohorts:
            if cohort not in section_slots:
                section_slots[cohort] = {}
            for slot in record.occupied_slots:
                if slot in section_slots[cohort]:
                    evt_a = registry.get_by_id(section_slots[cohort][slot])
                    evt_b = registry.get_by_id(record.event_id)
                    is_real_collision = CohortParticipationResolver.is_collision(cohort, evt_a, evt_b)
                    if is_real_collision:
                        errors_no_bypass.append(
                            f"Section Overlap! Cohort '{cohort}' is double booked at slot {slot} "
                            f"between event '{section_slots[cohort][slot]}' and event '{record.event_id}'."
                        )
                else:
                    section_slots[cohort][slot] = record.event_id

    # 2. Faculty collision detection
    faculty_slots = {}
    for record in index.get_all_records():
        for fac in record.participating_faculty:
            if fac not in faculty_slots:
                faculty_slots[fac] = {}
            for slot in record.occupied_slots:
                if slot in faculty_slots[fac]:
                    evt_a = registry.get_by_id(faculty_slots[fac][slot])
                    evt_b = registry.get_by_id(record.event_id)
                    if evt_a and evt_b and evt_a.course_code == evt_b.course_code:
                        # same subject
                        continue
                    errors_no_bypass.append(
                        f"Faculty Overlap! Instructor '{fac}' is double booked at slot {slot} "
                        f"between event '{faculty_slots[fac][slot]}' and event '{record.event_id}'."
                    )
                else:
                    faculty_slots[fac][slot] = record.event_id

    # 3. Room collision detection
    room_slots = {}
    for record in index.get_all_records():
        if record.assigned_room:
            # Strip _Y4 to check physical room overlaps!
            room = record.assigned_room.replace("_Y4", "")
            if room not in room_slots:
                room_slots[room] = {}
            for slot in record.occupied_slots:
                if slot in room_slots[room]:
                    evt_a = registry.get_by_id(room_slots[room][slot])
                    evt_b = registry.get_by_id(record.event_id)
                    is_real_collision = True
                    if evt_a and evt_b:
                        shared_cohorts = set(evt_a.participating_cohorts) & set(evt_b.participating_cohorts)
                        if shared_cohorts:
                            cohort_sample = next(iter(shared_cohorts))
                            is_real_collision = CohortParticipationResolver.is_collision(cohort_sample, evt_a, evt_b)
                        else:
                            is_real_collision = True
                    if is_real_collision:
                        errors_no_bypass.append(
                            f"Room Overlap! Room '{room}' is double booked at slot {slot} "
                            f"between event '{room_slots[room][slot]}' and event '{record.event_id}'."
                        )
                else:
                    room_slots[room][slot] = record.event_id
                    
    print(f"\nReal Collisions without bypass: {len(errors_no_bypass)}")
    for err in errors_no_bypass[:20]:
        print(f" - {err}")
    if len(errors_no_bypass) > 20:
        print(f" ... and {len(errors_no_bypass) - 20} more.")

if __name__ == "__main__":
    check_overlaps()
