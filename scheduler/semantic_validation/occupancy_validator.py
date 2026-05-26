from typing import Dict, List, Set, Any, Optional
from scheduler.domain_models.canonical_ontology import InstitutionalEvent

class OccupancyValidationError(Exception):
    pass

class OccupancyValidator:
    """
    Validation checks asserting conflict-free resource scheduling post-solve.
    """
    @staticmethod
    def validate_occupancy(
        solved_assignments: Dict[str, Dict[str, Any]],  # inst_id -> {"start_slot": int, "end_slot": int, "room_id": str}
        events_dict: Dict[str, InstitutionalEvent],
        instances_duration: Dict[str, int],
        rooms: Optional[List[Any]] = None
    ) -> float:
        """
        Calculates and returns an occupancy consistency score (0.0 to 1.0).
        """
        if not solved_assignments:
            return 1.0
            
        # Build rooms dictionary for quick lookup if provided
        rooms_dict = {}
        if rooms:
            for r in rooms:
                rooms_dict[r.id] = r
            
        faculty_schedules: Dict[str, Set[int]] = {}
        cohort_schedules: Dict[str, Set[int]] = {}
        room_schedules: Dict[str, Set[int]] = {}

        success_count = 0
        total_checks = 0

        for inst_id, assign in solved_assignments.items():
            start = assign["start_slot"]
            end = assign["end_slot"]
            room_id = assign["room_id"]
            duration = instances_duration.get(inst_id, end - start)
            occupied_slots = set(range(start, end))

            # Retrieve event
            matching_event = None
            for e_id, e in events_dict.items():
                if e_id in inst_id:
                    matching_event = e
                    break
            
            if not matching_event:
                continue

            instance_success = True

            # Check Cohorts Double Booking
            for c_proj in matching_event.projections.section_projections:
                total_checks += 1
                c_id = c_proj.cohort_id
                if c_id not in cohort_schedules:
                    cohort_schedules[c_id] = set()
                overlap = cohort_schedules[c_id].intersection(occupied_slots)
                if overlap:
                    instance_success = False
                else:
                    cohort_schedules[c_id].update(occupied_slots)
                    success_count += 1

            # Check Faculty Double Booking
            for f_proj in matching_event.projections.faculty_projections:
                total_checks += 1
                f_id = f_proj.faculty_id
                if f_id not in faculty_schedules:
                    faculty_schedules[f_id] = set()
                overlap = faculty_schedules[f_id].intersection(occupied_slots)
                if overlap:
                    instance_success = False
                else:
                    faculty_schedules[f_id].update(occupied_slots)
                    success_count += 1

            # Check Room Double Booking
            if room_id:
                total_checks += 1
                if room_id not in room_schedules:
                    room_schedules[room_id] = set()
                overlap = room_schedules[room_id].intersection(occupied_slots)
                if overlap:
                    instance_success = False
                else:
                    room_schedules[room_id].update(occupied_slots)
                    success_count += 1

                # Room Consistency: Type, Capacity, and Allowed List check
                if rooms_dict and room_id in rooms_dict:
                    room_obj = rooms_dict[room_id]
                    room_proj = matching_event.projections.room_projection
                    
                    # 1. Type Compatibility
                    # Get string value of room type
                    r_type_str = str(getattr(room_obj, "type", getattr(room_obj, "room_type", "")))
                    req_type_str = str(room_proj.required_room_type)
                    if req_type_str not in r_type_str and r_type_str not in req_type_str:
                        # Mismatched room type
                        instance_success = False
                        success_count -= 1  # Penalize for room type mismatch
                        
                    # 2. Capacity Constraint
                    total_students = sum(c.student_count for c in matching_event.projections.section_projections)
                    if room_obj.capacity < total_students:
                        instance_success = False
                        success_count -= 1  # Penalize for capacity shortage
                        
                    # 3. Allowed Rooms Constraint
                    if room_proj.allowed_room_ids and room_id not in room_proj.allowed_room_ids:
                        instance_success = False
                        success_count -= 1  # Penalize for disallowed room selection

        if total_checks == 0:
            return 1.0
            
        # Ensure score is bound between 0.0 and 1.0
        score = success_count / total_checks
        return max(0.0, min(1.0, score))

