from typing import List, Dict, Set, Any, Optional
from scheduler.domain_models.canonical_ontology import InstitutionalEvent
from scheduler.domain_models.models import Faculty

class FacultyConsistencyValidator:
    """
    Checks faculty limits: weekly/daily load impact and availability exclusions.
    """
    @staticmethod
    def validate_faculty_consistency(
        solved_assignments: Dict[str, Dict[str, Any]],
        events_dict: Dict[str, InstitutionalEvent],
        instances_duration: Dict[str, int],
        faculties: List[Faculty],
        periods_per_day: int = 8
    ) -> float:
        """
        Returns a faculty load and availability consistency score (0.0 to 1.0).
        """
        if not faculties:
            return 1.0
            
        faculties_dict = {f.id: f for f in faculties}
        
        # Track load
        faculty_weekly_hours = {f.id: 0 for f in faculties}
        faculty_daily_hours = {f.id: {} for f in faculties} # fid -> {day: hours}
        faculty_availability_violations = {f.id: 0 for f in faculties}

        for inst_id, assign in solved_assignments.items():
            start = assign["start_slot"]
            end = assign["end_slot"]
            duration = instances_duration.get(inst_id, end - start)
            
            matching_event = None
            for e_id, e in events_dict.items():
                if e_id in inst_id:
                    matching_event = e
                    break
            
            if not matching_event:
                continue

            for f_proj in matching_event.projections.faculty_projections:
                fid = f_proj.faculty_id
                if fid not in faculties_dict:
                    continue
                    
                # Track weekly load
                faculty_weekly_hours[fid] += duration
                
                # Track daily load & availability violations per slot
                fac = faculties_dict[fid]
                for offset in range(duration):
                    slot = start + offset
                    day = slot // periods_per_day
                    period = slot % periods_per_day
                    
                    # Daily load tracking
                    faculty_daily_hours[fid][day] = faculty_daily_hours[fid].get(day, 0) + 1
                    
                    # Availability check
                    for window in fac.unavailable_windows:
                        if window.day == day and window.start_period <= period <= window.end_period:
                            faculty_availability_violations[fid] += 1

        success_checks = 0
        total_checks = 3 * len(faculties)

        for fid, fac in faculties_dict.items():
            # Invariant 1: Weekly load constraint
            weekly_load = faculty_weekly_hours[fid]
            if weekly_load <= fac.max_weekly_load:
                success_checks += 1
                
            # Invariant 2: Daily load constraint
            daily_ok = True
            for day, hours in faculty_daily_hours[fid].items():
                if hours > fac.max_daily_load:
                    daily_ok = False
                    break
            if daily_ok:
                success_checks += 1
                
            # Invariant 3: Availability exclusion constraint
            if faculty_availability_violations[fid] == 0:
                success_checks += 1

        return success_checks / total_checks

