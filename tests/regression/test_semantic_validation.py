from scheduler.domain_models.canonical_ontology import (
    InstitutionalEvent, EventIdentity, EventProjection, FacultyProjection,
    SectionProjection, RoomProjection, OccupancyBinding, ClassType
)
from scheduler.domain_models.models import Faculty
from scheduler.semantic_validation.institutional_semantics_validator import InstitutionalSemanticsValidator
from scheduler.rendering.event_projection_renderer import EventProjectionRenderer

def test_semantic_validation_kernel_telemetry():
    # 1. Seed canonical event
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

    # Build layout views
    renderer = EventProjectionRenderer(periods_per_day=4, days_per_week=5)
    grids_result = renderer.generate_all_views(
        solved_assignments=solved_assignments,
        events_dict=events_dict,
        instances_duration=instances_duration,
        cohort_ids=["sec_aiml_a", "sec_aiml_b"],
        faculty_ids=["fac_kannan"],
        room_ids=["room_lh1"],
        rooms_names=rooms_names
    )

    # 3. Setup Validator Orchestrator
    faculties = [
        Faculty(id="fac_kannan", name="Dr. S. Kannan", department="CS", max_daily_load=4, max_weekly_load=12)
    ]
    
    validator = InstitutionalSemanticsValidator(
        events=[event],
        faculties=faculties,
        periods_per_day=4,
        days_per_week=5
    )

    # Calculate metrics
    sync_groups = [
        [f"inst_{event.id}_occ_0"],
        [f"inst_{event.id}_occ_1"],
        [f"inst_{event.id}_occ_2"]
    ]
    
    telemetry = validator.evaluate_schedule_telemetry(
        solved_assignments=solved_assignments,
        instances_duration=instances_duration,
        sync_groups=sync_groups,
        section_grids=grids_result["section_grids"]
    )

    # 4. Verify Metrics
    assert telemetry["duplicate_event_count"] == 0
    assert telemetry["projection_synchronization_score"] == 100.0
    assert telemetry["occupancy_consistency_score"] == 100.0
    assert telemetry["rendering_consistency_score"] == 100.0
    assert telemetry["semantic_integrity_score"] == 100.0


def test_semantic_validation_violations():
    from scheduler.domain_models.models import Room, TimeWindow
    
    # 1. Seed canonical event
    identity = EventIdentity(
        subject_code="26CSE1001J",
        class_type=ClassType.THEORY,
        cohort_ids={"sec_aiml_a"},
        faculty_ids={"fac_kannan"},
        sequence_index=0
    )
    
    fac_proj = FacultyProjection(
        faculty_id="fac_kannan",
        name="Dr. S. Kannan",
        weekly_load_impact=3
    )
    
    cohort_projs = [
        SectionProjection(cohort_id="sec_aiml_a", name="Section AIML A", student_count=60)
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
        weekly_frequency=1,
        contiguous_required=1
    )
    
    event = InstitutionalEvent(
        identity=identity,
        subject_name="PPS",
        projections=projection,
        occupancy_binding=binding
    )

    # 2. Mock Solved Assignments
    solved_assignments = {
        f"inst_{event.id}_occ_0": {"start_slot": 0, "end_slot": 1, "room_id": "room_lh1"}
    }
    events_dict = {event.id: event}
    instances_duration = {
        f"inst_{event.id}_occ_0": 1
    }
    
    # Grid showing a phantom slot for 26CSE1001J at slot 3 (not in solved assignments)
    section_grids = {
        "sec_aiml_a": [
            ["26CSE1001J"],  # slot 0
            ["FREE"],        # slot 1
            ["FREE"],        # slot 2
            ["26CSE1001J"]   # slot 3 (Phantom!)
        ]
    }

    # Setup faculties with an unavailability window that overlaps slot 0 (Monday Period 1)
    faculties = [
        Faculty(
            id="fac_kannan",
            name="Dr. S. Kannan",
            department="CS",
            max_daily_load=4,
            max_weekly_load=12,
            unavailable_windows=[
                TimeWindow(day=0, start_period=0, end_period=0)  # Unavailability at slot 0!
            ]
        )
    ]
    
    # Setup room with insufficient capacity (capacity = 40, cohort student count = 60)
    rooms = [
        Room(
            id="room_lh1",
            name="Lecture Hall 1",
            type="LECTURE_HALL",
            capacity=40,  # Capacity Violation!
            building="A-Block"
        )
    ]
    
    # 3. Setup Validator Orchestrator with physical rooms passed
    validator = InstitutionalSemanticsValidator(
        events=[event],
        faculties=faculties,
        periods_per_day=4,
        days_per_week=5,
        rooms=rooms
    )

    # Calculate metrics
    sync_groups = [
        [f"inst_{event.id}_occ_0", "inst_missing_sync"]  # Sync mismatch! (missing sync is not scheduled)
    ]
    
    telemetry = validator.evaluate_schedule_telemetry(
        solved_assignments=solved_assignments,
        instances_duration=instances_duration,
        sync_groups=sync_groups,
        section_grids=section_grids
    )

    # 4. Verify Metrics
    # Faculty availability check should fail, score should be less than 100
    assert telemetry["faculty_load_score"] < 100.0
    
    # Room capacity check should fail, score should be less than 100
    assert telemetry["occupancy_consistency_score"] < 100.0
    
    # Rendering check should detect the phantom slot, score should be less than 100
    assert telemetry["rendering_consistency_score"] < 100.0
    
    # Synchronization mismatch check should fail, score should be less than 100
    assert telemetry["sync_alignment_score"] < 100.0
    
    # Overall score must reflect these violations
    assert telemetry["semantic_integrity_score"] < 100.0

