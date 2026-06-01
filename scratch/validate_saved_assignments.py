import os
import sys
import json

# Add project root to python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from render_project_timetables import load_json_academic_profile
from scheduler.domain_models.institutional_event import InstitutionalEventRegistry, InstitutionalEvent
from scheduler.occupancy.event_occupancy_index import EventOccupancyIndex, EventOccupancyRecord
from scheduler.occupancy.cohort_participation_resolver import CohortParticipationResolver

def validate_saved():
    json_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "../timetables/academic_profile.json"))
    saved_assignments_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "../timetables/saved_assignments.json"))
    
    print("Loading academic profile...")
    subjects, faculties, rooms, sections, calendar, cohort_groups, shared_blocks, sync_clusters, elective_groups, section_home_rooms = load_json_academic_profile(json_path)
    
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
        saved_assignments = json.load(f)

    registry = InstitutionalEventRegistry()
    for inst_id, assign in saved_assignments.items():
        if inst_id not in instances_by_id:
            continue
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
    for inst_id, assign in saved_assignments.items():
        if inst_id not in instances_by_id:
            continue
        evt = registry.get_by_id(inst_id)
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

    faculty_errors = []
    lab_errors = []
    cohort_errors = []
    homeroom_errors = []

    # 1. Cohort validation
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
                        cohort_errors.append(
                            f"Cohort overlap: {cohort} at slot {slot} between {evt_a.course_code} ({section_slots[cohort][slot]}) and {evt_b.course_code} ({record.event_id})"
                        )
                else:
                    section_slots[cohort][slot] = record.event_id

    # 2. Faculty validation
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
                        # same elective taught concurrently (combined class)
                        continue
                    faculty_errors.append(
                        f"Faculty overlap: {fac} at slot {slot} between {evt_a.course_code} ({faculty_slots[fac][slot]}) and {evt_b.course_code} ({record.event_id})"
                    )
                else:
                    faculty_slots[fac][slot] = record.event_id

    # 3. Room validation
    room_slots = {}
    for record in index.get_all_records():
        if record.assigned_room:
            # Check if lab
            is_lab = record.assigned_room.startswith("LAB-")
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
                        err_str = f"Room overlap: {room} (original={record.assigned_room}) at slot {slot} between {evt_a.course_code} ({room_slots[room][slot]}) and {evt_b.course_code} ({record.event_id})"
                        if is_lab:
                            lab_errors.append(err_str)
                        else:
                            homeroom_errors.append(err_str)
                else:
                    room_slots[room][slot] = record.event_id

    print(f"\nValidation Results for saved_assignments.json:")
    print(f"Faculty Overlaps: {len(faculty_errors)}")
    for e in faculty_errors[:5]:
        print(f"  - {e}")
        
    print(f"Lab Room Overlaps: {len(lab_errors)}")
    for e in lab_errors[:5]:
        print(f"  - {e}")

    print(f"Cohort Overlaps: {len(cohort_errors)}")
    for e in cohort_errors[:5]:
        print(f"  - {e}")

    print(f"Home Classroom Overlaps (Expected due to Option A): {len(homeroom_errors)}")
    print(f"  Total Home Room Overlaps: {len(homeroom_errors)}")

if __name__ == "__main__":
    validate_saved()
