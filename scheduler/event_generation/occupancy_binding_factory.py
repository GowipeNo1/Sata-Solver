from typing import Any, List
from ortools.sat.python import cp_model
from scheduler.event_generation.event_registry import EventRegistry

class OccupancyBindingFactory:
    """
    Translates temporal intervals to timeslot occupancy variables on resource schedules.
    Implements the linear channeling implication constraints.
    """
    def __init__(self, model: cp_model.CpModel, registry: EventRegistry, timeslots: List[int]):
        self.model = model
        self.registry = registry
        self.timeslots = timeslots

    def bind_resource_occupancy(
        self,
        instance_id: str,
        res_type: str,  # "FACULTY", "STUDENT_COHORT", "ROOM"
        res_id: str,
        presence_var: Any,
        start_var: cp_model.IntVar,
        end_var: cp_model.IntVar
    ):
        """
        Channels the start and end decision variables of an event instance
        to a series of discrete Boolean variables for each timeslot.
        """
        for t in self.timeslots:
            active_var = self.model.NewBoolVar(f"active_{instance_id}_{res_type}_{res_id}_at_{t}")
            
            # 1. active_var implies presence_var
            self.model.AddImplication(active_var, presence_var)
            
            # 2. active_var implies start_var <= t
            self.model.Add(start_var <= t).OnlyEnforceIf(active_var)
            
            # 3. active_var implies end_var > t
            self.model.Add(end_var > t).OnlyEnforceIf(active_var)
            
            # 4. Inverse implications (if the event is present but active is false, it must be either before or after t)
            before = self.model.NewBoolVar(f"before_{instance_id}_{res_type}_{res_id}_at_{t}")
            after = self.model.NewBoolVar(f"after_{instance_id}_{res_type}_{res_id}_at_{t}")
            
            self.model.Add(start_var > t).OnlyEnforceIf(before)
            self.model.Add(end_var <= t).OnlyEnforceIf(after)
            
            # Sum of before + after + active must be at least 1 when the event is present
            self.model.Add(before + after + active_var >= presence_var)
            
            # Register in the occupancy grid of the registry
            grid_key = (res_type, res_id, t)
            if grid_key not in self.registry.occupancy_grid:
                self.registry.occupancy_grid[grid_key] = []
            self.registry.occupancy_grid[grid_key].append(active_var)
