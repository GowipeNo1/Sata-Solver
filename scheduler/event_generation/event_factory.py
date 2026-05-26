from typing import List, Dict, Any, Set
from ortools.sat.python import cp_model
from scheduler.domain_models.canonical_ontology import InstitutionalEvent, ProjectionType
from scheduler.event_generation.event_registry import EventRegistry
from scheduler.event_generation.projection_factory import ProjectionFactory
from scheduler.event_generation.occupancy_binding_factory import OccupancyBindingFactory

class EventFactory:
    """
    Core orchestrator factory coordinates variables, room selections, and resource projections.
    """
    def __init__(
        self,
        model: cp_model.CpModel,
        registry: EventRegistry,
        timeslots: List[int]
    ):
        self.model = model
        self.registry = registry
        self.timeslots = timeslots
        
        self.projection_factory = ProjectionFactory(self.model, self.registry)
        self.binding_factory = OccupancyBindingFactory(self.model, self.registry, self.timeslots)

    def instantiate_event_instance(
        self,
        event: InstitutionalEvent,
        instance_idx: int,
        allowed_room_ids: List[str]
    ):
        """
        Builds the CP-SAT decision variables for an event instance, projects onto allowed rooms,
        and propagates occupancy tracking on cohorts and faculty timelines.
        """
        instance_id = f"inst_{event.id}_occ_{instance_idx}"
        duration = event.occupancy_binding.duration_periods
        max_slot = len(self.timeslots)
        
        # 1. Prevent duplicate variables registration
        if instance_id in self.registry.variables:
            raise ValueError(f"Duplicate event instance variable generation: {instance_id}")

        # 2. Build temporal variables
        presence_var = self.model.NewBoolVar(f"presence_{instance_id}")
        start_var = self.model.NewIntVar(0, max_slot - duration, f"start_{instance_id}")
        end_var = self.model.NewIntVar(duration, max_slot, f"end_{instance_id}")
        
        # Instantiate optional interval
        interval_var = self.model.NewOptionalIntervalVar(
            start_var, duration, end_var, presence_var, f"interval_{instance_id}"
        )
        
        # Register in Registry
        self.registry.register_variables(instance_id, start_var, end_var, interval_var, presence_var)

        # 3. Project onto Rooms (Room choices allocation)
        self.projection_factory.project_room_allocation(
            instance_id=instance_id,
            room_ids=allowed_room_ids,
            presence_var=presence_var
        )

        # 4. Project occupancy onto cohorts
        for sec_proj in event.projections.section_projections:
            self.binding_factory.bind_resource_occupancy(
                instance_id=instance_id,
                res_type="STUDENT_COHORT",
                res_id=sec_proj.cohort_id,
                presence_var=presence_var,
                start_var=start_var,
                end_var=end_var
            )

        # 5. Project occupancy onto faculty
        for fac_proj in event.projections.faculty_projections:
            self.binding_factory.bind_resource_occupancy(
                instance_id=instance_id,
                res_type="FACULTY",
                res_id=fac_proj.faculty_id,
                presence_var=presence_var,
                start_var=start_var,
                end_var=end_var
            )
