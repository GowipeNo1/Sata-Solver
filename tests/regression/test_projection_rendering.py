from ortools.sat.python import cp_model
from scheduler.domain_models.canonical_ontology import (
    InstitutionalEvent, EventIdentity, EventProjection, FacultyProjection,
    SectionProjection, RoomProjection, OccupancyBinding, ClassType
)
from scheduler.rendering.event_projection_renderer import EventProjectionRenderer

def test_projection_rendering_pipeline():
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

    # 2. Mock Solved Assignments
    solved_assignments = {
        f"inst_{event.id}_occ_0": {"start_slot": 0, "end_slot": 1, "room_id": "room_lh1"},
        f"inst_{event.id}_occ_1": {"start_slot": 3, "end_slot": 4, "room_id": "room_lh1"},
        f"inst_{event.id}_occ_2": {"start_slot": 6, "end_slot": 7, "room_id": "room_lh1"}
    }

    events_dict = {event.id: event}
    instances_duration = {
        f"inst_{event.id}_occ_0": 1,
        f"inst_{event.id}_occ_1": 1,
        f"inst_{event.id}_occ_2": 1
    }
    
    rooms_names = {"room_lh1": "Lecture Hall 1"}

    # 3. Build Projection Views
    renderer = EventProjectionRenderer(periods_per_day=4, days_per_week=5)
    
    result = renderer.generate_all_views(
        solved_assignments=solved_assignments,
        events_dict=events_dict,
        instances_duration=instances_duration,
        cohort_ids=["sec_aiml_a", "sec_aiml_b"],
        faculty_ids=["fac_kannan"],
        room_ids=["room_lh1"],
        rooms_names=rooms_names
    )

    # 4. Verify views exist and are correct
    assert "section_grids" in result
    assert "faculty_grids" in result
    assert "room_grids" in result

    # Check Section Grid Cell contents
    grid_a = result["section_grids"]["sec_aiml_a"]
    # Occ 0 starts at 0 (Mon Period 1)
    assert "26CSE1001J" in grid_a[0][0]
    # Occ 1 starts at 3 (Mon Period 4)
    assert "26CSE1001J" in grid_a[3][0]
    
    # Check Faculty Grid
    grid_fac = result["faculty_grids"]["fac_kannan"]
    assert "26CSE1001J" in grid_fac[0][0]
    
    # Check Room Grid
    grid_room = result["room_grids"]["room_lh1"]
    assert "26CSE1001J" in grid_room[0][0]
