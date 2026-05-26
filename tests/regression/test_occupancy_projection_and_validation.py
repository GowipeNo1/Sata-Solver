import pytest
from scheduler.domain_models.institutional_event import InstitutionalEvent, InstitutionalEventRegistry
from scheduler.occupancy.event_occupancy_index import EventOccupancyIndex, EventOccupancyRecord
from scheduler.rendering.projection_builders import (
    SectionProjectionBuilder, FacultyProjectionBuilder, RoomProjectionBuilder, InstitutionalProjectionBuilder, ViewCellDTO
)
from scheduler.semantic_validation.semantic_validator import SemanticValidator, SemanticValidationError

def test_projection_builders_and_dtos():
    # 1. Create Registry and Register Events
    registry = InstitutionalEventRegistry()
    
    evt1 = InstitutionalEvent(
        event_id="EVT:MATH101",
        course_code="MATH101",
        course_name="Calculus",
        participating_cohorts=["SEC-A", "SEC-B"],
        faculty_ids=["FAC-BOB"],
        duration_slots=2,
        required_room_type="LECTURE_HALL",
        requires_lab=False,
        session_type="LECTURE",
        recurrence_pattern=None
    )
    
    evt2 = InstitutionalEvent(
        event_id="EVT:CS102",
        course_code="CS102",
        course_name="OOP",
        participating_cohorts=["SEC-A"],
        faculty_ids=["FAC-ALICE"],
        duration_slots=1,
        required_room_type="LECTURE_HALL",
        requires_lab=False,
        session_type="LECTURE",
        recurrence_pattern=None
    )
    
    registry.register(evt1)
    registry.register(evt2)
    
    # 2. Setup Occupancy Index
    index = EventOccupancyIndex()
    
    rec1 = EventOccupancyRecord(
        event_id="EVT:MATH101",
        assigned_timeslot=0,  # slot 0 and 1
        duration_slots=2,
        assigned_room="RM101",
        participating_cohorts=["SEC-A", "SEC-B"],
        participating_faculty=["FAC-BOB"]
    )
    
    rec2 = EventOccupancyRecord(
        event_id="EVT:CS102",
        assigned_timeslot=2,  # slot 2
        duration_slots=1,
        assigned_room="RM101",
        participating_cohorts=["SEC-A"],
        participating_faculty=["FAC-ALICE"]
    )
    
    index.add_record(rec1)
    index.add_record(rec2)
    
    # Test Section Views
    sec_a_view = SectionProjectionBuilder.build_projection("SEC-A", index, registry)
    assert 0 in sec_a_view
    assert 1 in sec_a_view
    assert 2 in sec_a_view
    
    cell0 = sec_a_view[0][0]
    assert cell0.course_code == "MATH101"
    assert cell0.room_id == "RM101"
    assert "SEC-B" in cell0.cohorts
    assert cell0.has_conflict is False
    
    # Test Faculty Views
    fac_bob_view = FacultyProjectionBuilder.build_projection("FAC-BOB", index, registry)
    assert 0 in fac_bob_view
    assert 1 in fac_bob_view
    assert 2 not in fac_bob_view
    
    # Test Room Views
    room_view = RoomProjectionBuilder.build_projection("RM101", index, registry)
    assert 0 in room_view
    assert 2 in room_view
    
    # Test Institutional Overview
    inst_view = InstitutionalProjectionBuilder.build_projection(index, registry)
    assert len(inst_view) == 3


def test_projection_conflict_highlighting():
    registry = InstitutionalEventRegistry()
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
    evt2 = InstitutionalEvent(
        event_id="EVT:CS102",
        course_code="CS102",
        course_name="OOP",
        participating_cohorts=["SEC-A"],
        faculty_ids=["FAC-ALICE"],
        duration_slots=1,
        required_room_type="LECTURE_HALL",
        requires_lab=False,
        session_type="LECTURE",
        recurrence_pattern=None
    )
    registry.register(evt1)
    registry.register(evt2)
    
    # Force a section double booking at timeslot 0
    index = EventOccupancyIndex()
    rec1 = EventOccupancyRecord(
        event_id="EVT:MATH101",
        assigned_timeslot=0,
        duration_slots=1,
        assigned_room="RM101",
        participating_cohorts=["SEC-A"],
        participating_faculty=["FAC-BOB"]
    )
    rec2 = EventOccupancyRecord(
        event_id="EVT:CS102",
        assigned_timeslot=0,
        duration_slots=1,
        assigned_room="RM102",
        participating_cohorts=["SEC-A"],
        participating_faculty=["FAC-ALICE"]
    )
    index.add_record(rec1)
    index.add_record(rec2)
    
    # Validate that builder correctly flags conflict = True
    sec_a_view = SectionProjectionBuilder.build_projection("SEC-A", index, registry)
    cells = sec_a_view[0]
    assert len(cells) == 2
    assert cells[0].has_conflict is True
    assert cells[1].has_conflict is True


def test_semantic_validator_guards_and_diagnostics():
    registry = InstitutionalEventRegistry()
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
    
    index = EventOccupancyIndex()
    rec1 = EventOccupancyRecord(
        event_id="EVT:MATH101",
        assigned_timeslot=0,
        duration_slots=1,
        assigned_room="RM101",
        participating_cohorts=["SEC-A"],
        participating_faculty=["FAC-BOB"]
    )
    index.add_record(rec1)
    
    validator = SemanticValidator()
    
    # 1. Healthy system passes
    solved_assignments = {
        "inst_EVT:MATH101_occ_0": {"start_slot": 0, "end_slot": 1, "room_id": "RM101"}
    }
    assert validator.validate_integrity(registry, index, solved_assignments) is True
    
    # Clean report check
    report = validator.generate_debug_report()
    assert "STATUS: CLEAN" in report
    
    # 2. Accidental Section-Owned interval generation detection (Regression guard)
    corrupted_solved = {
        "THEORY_sec_A_MATH101_h0": {"start_slot": 0, "end_slot": 1, "room_id": "RM101"}
    }
    with pytest.raises(SemanticValidationError, match="Section-owned or resource-owned interval"):
        validator.validate_integrity(registry, index, corrupted_solved)
        
    # Check corruption report/trace
    corrupted_report = validator.generate_debug_report()
    assert "STATUS: CORRUPTED" in corrupted_report
    assert "RESOURCE_OWNED_INTERVAL_REGRESSION" in corrupted_report
    
    trace = validator.generate_corruption_trace()
    assert "THEORY_sec_A_MATH101_h0" in trace

    # 3. Orphan occupancy detection
    orphan_index = EventOccupancyIndex()
    orphan_rec = EventOccupancyRecord(
        event_id="EVT_ORPHAN",
        assigned_timeslot=0,
        duration_slots=1,
        assigned_room="RM101",
        participating_cohorts=["SEC-A"],
        participating_faculty=["FAC-BOB"]
    )
    orphan_index.add_record(orphan_rec)
    
    with pytest.raises(SemanticValidationError, match="Orphan occupancy entry found"):
        validator.validate_integrity(registry, orphan_index, solved_assignments)
