from typing import Dict, List, Set, Any
from scheduler.domain_models.canonical_ontology import InstitutionalEvent

class OccupancyValidationError(Exception):
    pass

class OccupancyValidator:
    """
    Validation checks asserting conflict-free resource scheduling post-solve.
    """
    @staticmethod
    def assert_occupancy_integrity(
        solved_assignments: Dict[str, Dict[str, Any]],  # inst_id -> {"start_slot": int, "end_slot": int, "room_id": str}
        events_dict: Dict[str, InstitutionalEvent],
        instances_duration: Dict[str, int],
        total_slots: int
    ):
        faculty_schedules: Dict[str, Set[int]] = {}
        cohort_schedules: Dict[str, Set[int]] = {}
        room_schedules: Dict[str, Set[int]] = {}

        for inst_id, assign in solved_assignments.items():
            start = assign["start_slot"]
            end = assign["end_slot"]
            room_id = assign["room_id"]
            duration = instances_duration[inst_id]
            
            # Simple bounds check
            if start < 0 or end > total_slots:
                raise OccupancyValidationError(f"Temporal bounds violation for {inst_id}: start={start}, end={end}")
            if end - start != duration:
                raise OccupancyValidationError(f"Duration mismatch for {inst_id}: scheduled {end-start}, expected {duration}")

            occupied_slots = set(range(start, end))

            # Retrieve event definitions
            # inst_id format is e.g. "inst_{event_id}_occ_{occ_idx}"
            # Let's extract event_id by stripping "inst_" prefix and trailing "_occ_{idx}"
            # Or we can search for a matching event.
            matching_event = None
            for e_id, e in events_dict.items():
                if e_id in inst_id:
                    matching_event = e
                    break
            
            if not matching_event:
                raise OccupancyValidationError(f"No registered event definition found for instance: {inst_id}")

            # Validate Cohorts
            for c_proj in matching_event.projections.section_projections:
                c_id = c_proj.cohort_id
                if c_id not in cohort_schedules:
                    cohort_schedules[c_id] = set()
                overlap = cohort_schedules[c_id].intersection(occupied_slots)
                if overlap:
                    raise OccupancyValidationError(f"Cohort Overlap: Student group '{c_id}' is double booked at slots {overlap}")
                cohort_schedules[c_id].update(occupied_slots)

            # Validate Faculty
            for f_proj in matching_event.projections.faculty_projections:
                f_id = f_proj.faculty_id
                if f_id not in faculty_schedules:
                    faculty_schedules[f_id] = set()
                overlap = faculty_schedules[f_id].intersection(occupied_slots)
                if overlap:
                    raise OccupancyValidationError(f"Faculty Overlap: Faculty member '{f_id}' is double booked at slots {overlap}")
                faculty_schedules[f_id].update(occupied_slots)

            # Validate Room
            if room_id:
                if room_id not in room_schedules:
                    room_schedules[room_id] = set()
                overlap = room_schedules[room_id].intersection(occupied_slots)
                if overlap:
                    raise OccupancyValidationError(f"Room Overlap: Room '{room_id}' is double booked at slots {overlap}")
                room_schedules[room_id].update(occupied_slots)

        print("[Occupancy Validator]: Passed. Zero conflicts detected.")
        return True
