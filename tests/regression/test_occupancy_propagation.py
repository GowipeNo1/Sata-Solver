from ortools.sat.python import cp_model
from scheduler.domain_models.canonical_ontology import (
    InstitutionalEvent, EventIdentity, EventProjection, FacultyProjection,
    SectionProjection, RoomProjection, OccupancyBinding, ClassType
)
from scheduler.occupancy.propagation_engine import OccupancyPropagationEngine
from scheduler.occupancy.occupancy_validator import OccupancyValidator

def test_occupancy_propagation_pipeline():
    # 1. Create Pydantic Canonical Event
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

    # 2. Setup Solver & Engine
    model = cp_model.CpModel()
    timeslots = list(range(10))
    engine = OccupancyPropagationEngine(model, timeslots)

    # Instantiate CP-SAT decision variables for occurrences
    vars_dict = {}
    allowed_rooms = ["room_lh1", "room_lh2"]
    
    for idx in range(event.occupancy_binding.weekly_frequency):
        inst_id = f"inst_{event.id}_occ_{idx}"
        
        presence = model.NewBoolVar(f"presence_{inst_id}")
        start = model.NewIntVar(0, 9, f"start_{inst_id}")
        end = model.NewIntVar(1, 10, f"end_{inst_id}")
        interval = model.NewOptionalIntervalVar(start, 1, end, presence, f"interval_{inst_id}")
        
        model.Add(presence == 1)
        model.Add(end == start + 1)
        
        # Build room choice allocation variables
        room_allocs = {}
        for r_id in allowed_rooms:
            room_active = model.NewBoolVar(f"room_{r_id}_for_{inst_id}")
            room_allocs[r_id] = room_active
            
        model.Add(sum(room_allocs.values()) == 1)
        
        # Propagate through the engine
        engine.propagate_event_occupancy(
            instance_id=inst_id,
            event=event,
            presence_var=presence,
            start_var=start,
            end_var=end,
            allocated_room_vars=room_allocs
        )
        
        vars_dict[inst_id] = {
            "start": start,
            "end": end,
            "room_allocs": room_allocs
        }

    # 3. Enforce conflict checks
    engine.enforce_propagation_constraints()

    # 4. Solve the model
    solver = cp_model.CpSolver()
    status = solver.Solve(model)
    
    assert status in [cp_model.OPTIMAL, cp_model.FEASIBLE]

    # 5. Extract results & Validate
    solved_assignments = {}
    for inst_id, d in vars_dict.items():
        start_val = solver.Value(d["start"])
        end_val = solver.Value(d["end"])
        
        assigned_room = ""
        for r_id, var in d["room_allocs"].items():
            if solver.Value(var) == 1:
                assigned_room = r_id
                break
                
        solved_assignments[inst_id] = {
            "start_slot": start_val,
            "end_slot": end_val,
            "room_id": assigned_room
        }

    # Validate using OccupancyValidator assertions
    events_dict = {event.id: event}
    instances_duration = {f"inst_{event.id}_occ_{idx}": 1 for idx in range(event.occupancy_binding.weekly_frequency)}
    
    valid_status = OccupancyValidator.assert_occupancy_integrity(
        solved_assignments=solved_assignments,
        events_dict=events_dict,
        instances_duration=instances_duration,
        total_slots=10
    )
    
    assert valid_status is True
