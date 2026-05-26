from typing import Dict, Any, List
from ortools.sat.python import cp_model

class CanonicalEventOccupancy:
    """
    Represents the canonical temporal footprint of an EventInstance.
    Maintains a single source of truth for the event's active states across all timeslots.
    """
    def __init__(self, instance_id: str, timeslots: List[int], model: cp_model.CpModel):
        self.instance_id = instance_id
        self.timeslots = timeslots
        self.model = model
        
        # Maps timeslot_id -> BoolVar indicating if this event is active at that slot
        self.active_vars: Dict[int, Any] = {}
        for t in timeslots:
            self.active_vars[t] = model.NewBoolVar(f"evt_active_{instance_id}_at_{t}")

    def channel_interval(self, presence_var: Any, start_var: cp_model.IntVar, end_var: cp_model.IntVar):
        """
        Enforces constraints linking the active state BoolVars to the interval bounds.
        """
        for t, active_var in self.active_vars.items():
            # 1. active_var implies presence_var
            self.model.AddImplication(active_var, presence_var)
            
            # 2. active_var implies start_var <= t
            self.model.Add(start_var <= t).OnlyEnforceIf(active_var)
            
            # 3. active_var implies end_var > t
            self.model.Add(end_var > t).OnlyEnforceIf(active_var)
            
            # 4. Inverse implication (if event is present but active is false, it must be outside [start, end-1])
            before = self.model.NewBoolVar(f"before_{self.instance_id}_t{t}")
            after = self.model.NewBoolVar(f"after_{self.instance_id}_t{t}")
            
            self.model.Add(start_var > t).OnlyEnforceIf(before)
            self.model.Add(end_var <= t).OnlyEnforceIf(after)
            
            # Sum of before + after + active must be at least 1 when the event is present
            self.model.Add(before + after + active_var >= presence_var)
