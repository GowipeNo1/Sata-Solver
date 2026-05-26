from typing import List, Dict, Set, Tuple, Any
from scheduler.domain_models.graph_models import (
    StudentCohortNode, FacultyNode, RoomNode, InstitutionalEventNode, EventInstanceNode
)

class SemanticValidationError(Exception):
    pass

class SemanticValidationKernel:
    """
    Validation engine ensuring semantic consistency and conflict-free schedules in the IEG-OS.
    """
    @staticmethod
    def validate_solution(
        solved_assignments: Dict[str, Dict[str, Any]],  # inst_id -> {"start_slot": int, "end_slot": int, "room_id": str}
        cohorts: List[StudentCohortNode],
        faculties: List[FacultyNode],
        rooms: List[RoomNode],
        events: List[InstitutionalEventNode],
        instances: List[EventInstanceNode],
        periods_per_day: int,
        days_per_week: int
    ):
        inst_dict = {i.id: i for i in instances}
        evt_dict = {e.id: e for e in events}
        total_slots = periods_per_day * days_per_week

        # 1. Structural Integrity & Temporal Validity Checks
        for inst_id, assign in solved_assignments.items():
            if inst_id not in inst_dict:
                raise SemanticValidationError(f"Orphaned event instance assignment detected: {inst_id}")
                
            inst = inst_dict[inst_id]
            event = evt_dict[inst.parent_event_id]
            start = assign["start_slot"]
            end = assign["end_slot"]
            room_id = assign["room_id"]
            
            if start < 0 or end > total_slots:
                raise SemanticValidationError(
                    f"Instance {inst_id} ({event.subject_code}) is scheduled outside calendar limits: [{start}, {end}]"
                )
            if end - start != inst.duration_periods:
                raise SemanticValidationError(
                    f"Instance {inst_id} scheduled duration ({end - start}) does not match required duration ({inst.duration_periods})"
                )

        # 2. Occupancy Exclusivity Checks (Resource Overlap Assertions)
        faculty_occupancy: Dict[str, Set[int]] = {f.id: set() for f in faculties}
        room_occupancy: Dict[str, Set[int]] = {r.id: set() for r in rooms}
        cohort_occupancy: Dict[str, Set[int]] = {c.id: set() for c in cohorts}

        for inst_id, assign in solved_assignments.items():
            inst = inst_dict[inst_id]
            event = evt_dict[inst.parent_event_id]
            start = assign["start_slot"]
            end = assign["end_slot"]
            room_id = assign["room_id"]
            occupied_slots = set(range(start, end))

            # Validate Faculty double booking
            for f_id in event.required_faculty_ids:
                overlap = faculty_occupancy[f_id].intersection(occupied_slots)
                if overlap:
                    raise SemanticValidationError(
                        f"Faculty Double Booking! Faculty {f_id} is assigned to multiple classes at slots {overlap} (violating event {inst_id})"
                    )
                faculty_occupancy[f_id].update(occupied_slots)

            # Validate Student Cohort double booking
            for c_id in event.required_cohort_ids:
                overlap = cohort_occupancy[c_id].intersection(occupied_slots)
                if overlap:
                    raise SemanticValidationError(
                        f"Cohort Double Booking! Cohort {c_id} is assigned to multiple classes at slots {overlap} (violating event {inst_id})"
                    )
                cohort_occupancy[c_id].update(occupied_slots)

            # Validate Room double booking
            if room_id:
                if room_id not in room_occupancy:
                    raise SemanticValidationError(f"Invalid Room allocation: Room ID {room_id} not defined in node list.")
                overlap = room_occupancy[room_id].intersection(occupied_slots)
                if overlap:
                    raise SemanticValidationError(
                        f"Room Double Booking! Room {room_id} is assigned to multiple events at slots {overlap} (violating event {inst_id})"
                    )
                room_occupancy[room_id].update(occupied_slots)

        print("[Semantic Validation Kernel]: All sanity assertions passed! 100% conflict-free.")
        return True
