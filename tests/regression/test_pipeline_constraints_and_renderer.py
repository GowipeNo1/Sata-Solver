import pytest
from scheduler.domain_models.institutional_event import InstitutionalEvent, InstitutionalEventRegistry
from scheduler.occupancy.event_occupancy_index import EventOccupancyIndex, EventOccupancyRecord
from scheduler.occupancy.event_assignment_pipeline import EventAssignmentPipeline, PipelineCommitError
from scheduler.occupancy.cohort_participation_resolver import CohortParticipationResolver, ParticipationType
from scheduler.rendering.projection_builders import SectionProjectionBuilder, FacultyProjectionBuilder, RoomProjectionBuilder
from scheduler.rendering.timetable_renderer_new import TimetableRenderer
from scheduler.semantic_validation.projection_consistency_validator import ProjectionConsistencyValidator, ProjectionDivergenceError
from scheduler.constraints.constraint_engine import ConstraintEngine

def test_event_assignment_pipeline_commit_and_rollback():
    registry = InstitutionalEventRegistry()
    index = EventOccupancyIndex()
    
    evt1 = InstitutionalEvent(
        event_id="EVT:MATH101",
        course_code="MATH101",
        course_name="Calculus",
        participating_cohorts=["SEC-A"],
        faculty_ids=["FAC-BOB"],
        duration_slots=2,
        required_room_type="LECTURE_HALL",
        requires_lab=False,
        session_type="LECTURE",
        recurrence_pattern=None
    )
    registry.register(evt1)
    
    pipeline = EventAssignmentPipeline(registry, index, periods_per_day=8, total_slots=40)
    
    # 1. Success commit
    assignments = [
        {"event_id": "EVT:MATH101", "assigned_timeslot": 0, "assigned_room": "RM101"}
    ]
    pipeline.commit_assignments(assignments)
    
    rec = index.get_record("EVT:MATH101")
    assert rec is not None
    assert rec.assigned_timeslot == 0
    assert rec.assigned_room == "RM101"
    
    # 2. Collision commit (should fail and rollback)
    evt2 = InstitutionalEvent(
        event_id="EVT:CS102",
        course_code="CS102",
        course_name="OOP",
        participating_cohorts=["SEC-A"],  # same section
        faculty_ids=["FAC-ALICE"],
        duration_slots=1,
        required_room_type="LECTURE_HALL",
        requires_lab=False,
        session_type="LECTURE",
        recurrence_pattern=None
    )
    registry.register(evt2)
    
    collision_assignments = [
        {"event_id": "EVT:CS102", "assigned_timeslot": 1, "assigned_room": "RM102"}  # Overlaps MATH101 at slot 1!
    ]
    
    with pytest.raises(PipelineCommitError, match="Transaction rolled back"):
        pipeline.commit_assignments(collision_assignments)
        
    # Verify CS102 is NOT registered in the index (rollback works)
    assert index.get_record("EVT:CS102") is None


def test_cohort_participation_resolver_and_elective_overlaps():
    registry = InstitutionalEventRegistry()
    
    # Core theory class (mandatory)
    core_evt = InstitutionalEvent(
        event_id="EVT:MATH101",
        course_code="MATH101",
        course_name="Calculus",
        participating_cohorts=["SEC-A"],
        faculty_ids=["FAC-BOB"],
        duration_slots=1,
        required_room_type="LECTURE_HALL",
        requires_lab=False,
        session_type="LECTURE",
        recurrence_pattern=None
    )
    
    # Elective class 1
    elec1 = InstitutionalEvent(
        event_id="EVT:ELEC1",
        course_code="ELEC1",
        course_name="Machine Learning",
        participating_cohorts=["SEC-A"],
        faculty_ids=["FAC-BOB"],
        duration_slots=1,
        required_room_type="LECTURE_HALL",
        requires_lab=False,
        session_type="LAB",  # counts as partial/elective
        recurrence_pattern=None,
        metadata={"elective": True}
    )
    
    # Elective class 2
    elec2 = InstitutionalEvent(
        event_id="EVT:ELEC2",
        course_code="ELEC2",
        course_name="Data Mining",
        participating_cohorts=["SEC-A"],
        faculty_ids=["FAC-ALICE"],
        duration_slots=1,
        required_room_type="LECTURE_HALL",
        requires_lab=False,
        session_type="LAB",  # counts as partial/elective
        recurrence_pattern=None,
        metadata={"elective": True}
    )
    
    registry.register(core_evt)
    registry.register(elec1)
    registry.register(elec2)
    
    # Verify participation types
    assert CohortParticipationResolver.resolve_participation("SEC-A", core_evt) == ParticipationType.FULL
    assert CohortParticipationResolver.resolve_participation("SEC-A", elec1) == ParticipationType.PARTIAL
    
    # Parallel electives in the same slot for the same cohort: NO collision
    assert CohortParticipationResolver.is_collision("SEC-A", elec1, elec2) is False
    
    # Core class and elective in parallel: YES collision
    assert CohortParticipationResolver.is_collision("SEC-A", core_evt, elec1) is True


def test_constraint_engine_validation():
    registry = InstitutionalEventRegistry()
    index = EventOccupancyIndex()
    
    # Create non-overlapping events
    evt1 = InstitutionalEvent(
        event_id="EVT:MATH101",
        course_code="MATH101",
        course_name="Calculus",
        participating_cohorts=["SEC-A"],
        faculty_ids=["FAC-BOB"],
        duration_slots=1,
        required_room_type="LECTURE_HALL",
        requires_lab=False,
        session_type="LECTURE",
        recurrence_pattern=None
    )
    registry.register(evt1)
    
    rec1 = EventOccupancyRecord(
        event_id="EVT:MATH101",
        assigned_timeslot=0,
        duration_slots=1,
        assigned_room="RM101",
        participating_cohorts=["SEC-A"],
        participating_faculty=["FAC-BOB"]
    )
    index.add_record(rec1)
    
    engine = ConstraintEngine(registry, index)
    report = engine.validate_all()
    
    # All checks must be empty list (clean)
    for violations in report.values():
        assert len(violations) == 0
        
    diagnostics = engine.get_diagnostics()
    assert "0 overlap violations" in diagnostics


def test_projection_consistency_validator_and_renderer():
    registry = InstitutionalEventRegistry()
    index = EventOccupancyIndex()
    
    evt = InstitutionalEvent(
        event_id="EVT:MATH101",
        course_code="MATH101",
        course_name="Calculus",
        participating_cohorts=["SEC-A"],
        faculty_ids=["FAC-BOB"],
        duration_slots=1,
        required_room_type="LECTURE_HALL",
        requires_lab=False,
        session_type="LECTURE",
        recurrence_pattern=None
    )
    registry.register(evt)
    
    rec = EventOccupancyRecord(
        event_id="EVT:MATH101",
        assigned_timeslot=0,
        duration_slots=1,
        assigned_room="RM101",
        participating_cohorts=["SEC-A"],
        participating_faculty=["FAC-BOB"]
    )
    index.add_record(rec)
    
    # Build projections
    sec_views = {"SEC-A": SectionProjectionBuilder.build_projection("SEC-A", index, registry)}
    fac_views = {"FAC-BOB": FacultyProjectionBuilder.build_projection("FAC-BOB", index, registry)}
    room_views = {"RM101": RoomProjectionBuilder.build_projection("RM101", index, registry)}
    
    # Calculate initial hash
    orig_hash = ProjectionConsistencyValidator.calculate_projection_hash({
        "sections": sec_views,
        "faculties": fac_views,
        "rooms": room_views
    })
    
    # Validator passes
    assert ProjectionConsistencyValidator.validate_projection_integrity(
        index, sec_views, fac_views, room_views, orig_hash
    ) is True
    
    # Renderer outputs test
    html = TimetableRenderer.render_html(sec_views["SEC-A"])
    assert "MATH101" in html
    
    csv_excel = TimetableRenderer.render_excel(sec_views["SEC-A"])
    assert "Calculus" in csv_excel
    
    pdf = TimetableRenderer.render_pdf(sec_views["SEC-A"])
    assert "MATH101" in pdf
    
    dashboard = TimetableRenderer.render_dashboard_dto(sec_views["SEC-A"])
    assert dashboard["view_status"] == "PROJECTIONS_STABLE"
