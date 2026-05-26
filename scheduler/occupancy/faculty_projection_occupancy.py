from typing import List, Dict, Any
from ortools.sat.python import cp_model

class FacultyProjectionOccupancy:
    """
    Manages the projected temporal occupancy for a Faculty member.
    """
    def __init__(self, faculty_id: str, timeslots: List[int]):
        self.faculty_id = faculty_id
        self.timeslots = timeslots
        # Maps timeslot_id -> List of BoolVars from events projected onto this instructor
        self.occupancies: Dict[int, List[Any]] = {t: [] for t in timeslots}

    def register_event_occupancy(self, timeslot_id: int, active_var: Any):
        """
        Projects an event's timeslot activity onto the instructor's timeline.
        """
        self.occupancies[timeslot_id].append(active_var)

    def enforce_conflict_prevention(self, model: cp_model.CpModel):
        """
        Applies mutually exclusive scheduling constraints: an instructor can teach at most 1 event per slot.
        """
        for t, active_list in self.occupancies.items():
            if len(active_list) > 1:
                model.Add(sum(active_list) <= 1)
