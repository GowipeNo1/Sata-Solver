from typing import Dict, Any, Tuple
from ortools.sat.python import cp_model
from scheduler.domain_models.canonical_ontology import InstitutionalEvent

class EventRegistry:
    """
    State registry tracking the collection of canonical InstitutionalEvent instances
    and mapping them to their corresponding CP-SAT model decision variables.
    Prevents duplicate event instantiation at the solver level.
    """
    def __init__(self):
        # Maps event canonical ID -> InstitutionalEvent domain model object
        self.events: Dict[str, InstitutionalEvent] = {}
        
        # Maps event_instance_id -> Dict of CP-SAT Variables:
        # {
        #   "start": IntVar,
        #   "end": IntVar,
        #   "interval": IntervalVar,
        #   "presence": BoolVar
        # }
        self.variables: Dict[str, Dict[str, Any]] = {}
        
        # Maps (event_instance_id, room_id) -> BoolVar (indicating room choice selection)
        self.room_allocations: Dict[Tuple[str, str], Any] = {}
        
        # Maps (resource_type, resource_id, timeslot_id) -> List of BoolVars representing active states
        self.occupancy_grid: Dict[Tuple[str, str, int], list] = {}

    def register_event(self, event: InstitutionalEvent):
        """
        Registers a canonical InstitutionalEvent in the domain registry.
        Asserts uniqueness of the canonical identity to prevent duplicate instantiation.
        """
        if event.id in self.events:
            raise ValueError(f"Duplicate InstitutionalEvent registration attempt: {event.id}")
        self.events[event.id] = event

    def register_variables(self, instance_id: str, start: Any, end: Any, interval: Any, presence: Any):
        """
        Links an event instance to its CP-SAT variables.
        """
        if instance_id in self.variables:
            raise ValueError(f"Duplicate variable registration for instance: {instance_id}")
        self.variables[instance_id] = {
            "start": start,
            "end": end,
            "interval": interval,
            "presence": presence
        }

    def register_room_allocation(self, instance_id: str, room_id: str, active_var: Any):
        """
        Registers room choice allocation variables.
        """
        self.room_allocations[(instance_id, room_id)] = active_var
