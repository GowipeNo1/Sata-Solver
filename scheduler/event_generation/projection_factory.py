from typing import List, Dict, Any, Tuple
from ortools.sat.python import cp_model
from scheduler.domain_models.canonical_ontology import InstitutionalEvent, ProjectionType
from scheduler.event_generation.event_registry import EventRegistry

class ProjectionFactory:
    """
    Orchestrates the bipartite projection mappings linking EventInstanceNode variables
    to resource-specific occupancy states (Faculty, Student Cohort, and Room timelines).
    """
    def __init__(self, model: cp_model.CpModel, registry: EventRegistry):
        self.model = model
        self.registry = registry

    def project_room_allocation(
        self,
        instance_id: str,
        room_ids: List[str],
        presence_var: Any
    ) -> Dict[str, Any]:
        """
        Creates Boolean decision variables indicating room choice allocations.
        Ensures exactly one room is allocated to a present event instance.
        """
        room_vars = {}
        for r_id in room_ids:
            room_active = self.model.NewBoolVar(f"room_{r_id}_for_{instance_id}")
            self.registry.register_room_allocation(instance_id, r_id, room_active)
            room_vars[r_id] = room_active

        # If the event is scheduled, exactly one room from the allowed subset must be active
        self.model.Add(sum(room_vars.values()) == 1).OnlyEnforceIf(presence_var)
        self.model.Add(sum(room_vars.values()) == 0).OnlyEnforceIf(presence_var.Not())
        
        return room_vars
