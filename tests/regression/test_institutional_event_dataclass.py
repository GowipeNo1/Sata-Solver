import pytest
from scheduler.domain_models.institutional_event import InstitutionalEvent, InstitutionalEventRegistry

def test_institutional_event_creation_and_validation():
    # Valid creation
    event = InstitutionalEvent(
        event_id="EVT:101",
        course_code="26CSE1001J",
        course_name="Programming for Problem Solving",
        participating_cohorts=["sec_aiml_a", "sec_aiml_b"],
        faculty_ids=["fac_kannan"],
        duration_slots=2,
        required_room_type="LECTURE_HALL",
        requires_lab=False,
        session_type="LECTURE",
        recurrence_pattern="WEEKLY",
        metadata={"dept": "CSE"}
    )
    assert event.event_id == "EVT:101"
    assert event.course_code == "26CSE1001J"
    
    # Invalid session type
    with pytest.raises(ValueError, match="session_type must be one of"):
        InstitutionalEvent(
            event_id="EVT:102",
            course_code="26CSE1001J",
            course_name="PPS",
            participating_cohorts=["sec_aiml_a"],
            faculty_ids=["fac_kannan"],
            duration_slots=2,
            required_room_type="LECTURE_HALL",
            requires_lab=False,
            session_type="INVALID_TYPE", # type: ignore
            recurrence_pattern=None
        )

    # Invalid empty cohorts
    with pytest.raises(ValueError, match="participating_cohorts must be a non-empty list"):
        InstitutionalEvent(
            event_id="EVT:103",
            course_code="26CSE1001J",
            course_name="PPS",
            participating_cohorts=[],
            faculty_ids=["fac_kannan"],
            duration_slots=2,
            required_room_type="LECTURE_HALL",
            requires_lab=False,
            session_type="LECTURE",
            recurrence_pattern=None
        )

def test_institutional_event_serialization():
    original = InstitutionalEvent(
        event_id="EVT:201",
        course_code="26CSE1002J",
        course_name="Data Structures",
        participating_cohorts=["sec_aiml_a"],
        faculty_ids=["fac_bob"],
        duration_slots=3,
        required_room_type="LABORATORY",
        requires_lab=True,
        session_type="LAB",
        recurrence_pattern=None,
        metadata={"semester": 3}
    )
    
    data = original.to_dict()
    assert data["event_id"] == "EVT:201"
    assert data["requires_lab"] is True
    
    restored = InstitutionalEvent.from_dict(data)
    assert restored == original
    assert restored.course_name == "Data Structures"
    assert restored.metadata == {"semester": 3}

def test_institutional_event_hashing_and_equality():
    event_a1 = InstitutionalEvent(
        event_id="EVT:301",
        course_code="26CSE1003J",
        course_name="DBMS",
        participating_cohorts=["sec_aiml_a"],
        faculty_ids=["fac_alice"],
        duration_slots=2,
        required_room_type="LECTURE_HALL",
        requires_lab=False,
        session_type="LECTURE",
        recurrence_pattern=None
    )
    
    event_a2 = InstitutionalEvent(
        event_id="EVT:301", # same ID, different details (should match by ID)
        course_code="26CSE9999J",
        course_name="Different DBMS",
        participating_cohorts=["sec_aiml_b"],
        faculty_ids=["fac_bob"],
        duration_slots=4,
        required_room_type="LABORATORY",
        requires_lab=True,
        session_type="LAB",
        recurrence_pattern="DAILY"
    )
    
    event_b = InstitutionalEvent(
        event_id="EVT:302",
        course_code="26CSE1003J",
        course_name="DBMS",
        participating_cohorts=["sec_aiml_a"],
        faculty_ids=["fac_alice"],
        duration_slots=2,
        required_room_type="LECTURE_HALL",
        requires_lab=False,
        session_type="LECTURE",
        recurrence_pattern=None
    )
    
    assert event_a1 == event_a2
    assert event_a1 != event_b
    
    # Hash check
    events_set = {event_a1, event_b}
    assert len(events_set) == 2
    assert event_a2 in events_set

def test_institutional_event_registry():
    registry = InstitutionalEventRegistry()
    
    evt1 = InstitutionalEvent(
        event_id="EVT:401",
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
    
    evt2 = InstitutionalEvent(
        event_id="EVT:402",
        course_code="MATH101",
        course_name="Calculus",
        participating_cohorts=["SEC-B"], # different cohort
        faculty_ids=["FAC-BOB"],
        duration_slots=2,
        required_room_type="LECTURE_HALL",
        requires_lab=False,
        session_type="LECTURE",
        recurrence_pattern=None
    )

    registry.register(evt1)
    registry.register(evt2)
    
    # Retrieval
    assert registry.get_by_id("EVT:401") == evt1
    assert registry.get_by_id("INVALID") is None
    
    assert registry.get_by_cohort("SEC-A") == [evt1]
    assert registry.get_by_faculty("FAC-BOB") == [evt1, evt2]
    assert registry.get_by_course("MATH101") == [evt1, evt2]
    
    # Duplicate ID registration check
    with pytest.raises(ValueError, match="already registered"):
        registry.register(evt1)
        
    # Semantic duplicate registration check
    dup_evt = InstitutionalEvent(
        event_id="EVT:403", # new ID
        course_code="MATH101", # same course
        course_name="Calculus",
        participating_cohorts=["SEC-A"], # same cohort
        faculty_ids=["FAC-BOB"], # same faculty
        duration_slots=2,
        required_room_type="LECTURE_HALL",
        requires_lab=False,
        session_type="LECTURE", # same session type
        recurrence_pattern=None
    )
    with pytest.raises(ValueError, match="Semantic duplication detected"):
        registry.register(dup_evt)
