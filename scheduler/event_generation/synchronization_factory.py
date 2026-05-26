from typing import List, Any
from ortools.sat.python import cp_model
from scheduler.event_generation.event_registry import EventRegistry

class SynchronizationFactory:
    """
    Enforces temporal alignment and synchronization constraints across parallel events,
    such as parallel elective tracks or joint cohort sessions.
    """
    def __init__(self, model: cp_model.CpModel, registry: EventRegistry):
        self.model = model
        self.registry = registry

    def synchronize_instances_lockstep(self, instance_ids: List[str]):
        """
        Forces multiple event instances to run at the exact same timeslot
        by aligning their start, end, and presence decision variables.
        """
        if len(instance_ids) <= 1:
            return

        # Pick the first instance as the anchor
        anchor_id = instance_ids[0]
        anchor_vars = self.registry.variables[anchor_id]

        for inst_id in instance_ids[1:]:
            inst_vars = self.registry.variables[inst_id]
            
            # Unify start, end, and presence variables in the solver model
            self.model.Add(inst_vars["start"] == anchor_vars["start"])
            self.model.Add(inst_vars["end"] == anchor_vars["end"])
            self.model.Add(inst_vars["presence"] == anchor_vars["presence"])
