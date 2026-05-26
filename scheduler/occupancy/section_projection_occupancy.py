from typing import List, Dict, Any
from ortools.sat.python import cp_model

class SectionProjectionOccupancy:
    """
    Manages the projected temporal occupancy for a Student Cohort.
    """
    def __init__(self, cohort_id: str, timeslots: List[int]):
        self.cohort_id = cohort_id
        self.timeslots = timeslots
        # Maps timeslot_id -> List of BoolVars from events projected onto this section
        self.occupancies: Dict[int, List[Any]] = {t: [] for t in timeslots}

    def register_event_occupancy(self, timeslot_id: int, active_var: Any):
        """
        Projects an event's timeslot activity onto the cohort's timeline.
        """
        self.occupancies[timeslot_id].append(active_var)

    def enforce_conflict_prevention(self, model: cp_model.CpModel):
        """
        Applies mutually exclusive scheduling constraints: a cohort can attend at most 1 event per slot.
        """
        for t, active_list in self.occupancies.items():
            if len(active_list) > 1:
                model.Add(sum(active_list) <= 1)
