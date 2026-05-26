from ortools.sat.python import cp_model
from scheduler.domain_models.canonical_ontology import (
    InstitutionalEvent, EventIdentity, EventProjection, FacultyProjection,
    SectionProjection, RoomProjection, OccupancyBinding, ClassType
)
from scheduler.event_generation.event_registry import EventRegistry
from scheduler.event_generation.event_factory import EventFactory
from scheduler.event_generation.synchronization_factory import SynchronizationFactory

def test_event_generation_pipeline_solving():
    # 1. Create Pydantic Canonical Domain Event
    identity = EventIdentity(
        subject_code="26CSE1001J",
        class_type=ClassType.THEORY,
        cohort_ids={"sec_aiml_a", "sec_aiml_b"},
        faculty_ids={"fac_kannan"},
        sequence_index=0
    )
    
    fac_proj = FacultyProjection(
        faculty_id="fac_kannan",
        name="Dr. S. Kannan",
        weekly_load_impact=3
    )
    
    cohort_projs = [
        SectionProjection(cohort_id="sec_aiml_a", name="Section AIML A", student_count=60),
        SectionProjection(cohort_id="sec_aiml_b", name="Section AIML B", student_count=60)
    ]
    
    room_proj = RoomProjection(
        required_room_type="LECTURE_HALL",
        capacity_demanded=150
    )
    
    projection = EventProjection(
        faculty_projections=[fac_proj],
        section_projections=cohort_projs,
        room_projection=room_proj
    )
    
    binding = OccupancyBinding(
        duration_periods=1,
        weekly_frequency=3,
        contiguous_required=1
    )
    
    event = InstitutionalEvent(
        identity=identity,
        subject_name="Programming for Problem Solving",
        projections=projection,
        occupancy_binding=binding
    )

    # 2. Setup Solver & Pipeline Factories
    model = cp_model.CpModel()
    registry = EventRegistry()
    registry.register_event(event)
    
    timeslots = list(range(10)) # Simple 10-slot timeline
    
    event_factory = EventFactory(model, registry, timeslots)
    
    # 3. Instantiate Event occurrences
    allowed_rooms = ["room_lh1", "room_lh2"]
    for idx in range(event.occupancy_binding.weekly_frequency):
        event_factory.instantiate_event_instance(
            event=event,
            instance_idx=idx,
            allowed_room_ids=allowed_rooms
        )
        
    # Force presence to 1
    for idx in range(event.occupancy_binding.weekly_frequency):
        inst_id = f"inst_{event.id}_occ_{idx}"
        model.Add(registry.variables[inst_id]["presence"] == 1)

    # 4. Apply Collision Prevention Constraints on Occupancy Grid
    for (res_type, res_id, t), active_list in registry.occupancy_grid.items():
        if len(active_list) > 1:
            model.Add(sum(active_list) <= 1)

    # 5. Solve the model
    solver = cp_model.CpSolver()
    status = solver.Solve(model)
    
    assert status in [cp_model.OPTIMAL, cp_model.FEASIBLE]
    
    # Verify that scheduled rooms are registered and unique per instance
    for idx in range(event.occupancy_binding.weekly_frequency):
        inst_id = f"inst_{event.id}_occ_{idx}"
        active_rooms = []
        for r_id in allowed_rooms:
            active_var = registry.room_allocations[(inst_id, r_id)]
            if solver.Value(active_var) == 1:
                active_rooms.append(r_id)
        # Exactly one room must be scheduled
        assert len(active_rooms) == 1
