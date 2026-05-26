import pytest
from pydantic import ValidationError
from scheduler.domain_models.canonical_ontology import (
    InstitutionalEvent, EventIdentity, EventProjection, FacultyProjection,
    SectionProjection, RoomProjection, OccupancyBinding, ClassType
)

def test_canonical_event_identity_and_integrity():
    # 1. Create valid EventIdentity
    identity = EventIdentity(
        subject_code="26CSE1001J",
        class_type=ClassType.THEORY,
        cohort_ids={"sec_aiml_a", "sec_aiml_b"},
        faculty_ids={"fac_kannan"},
        sequence_index=0
    )
    
    assert identity.canonical_id.startswith("EVT:26CSE1001J:THEORY:")
    
    # 2. Setup Projections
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
        capacity_demanded=150,
        equipment_tags={"PROJECTOR"}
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
    
    # 3. Construct InstitutionalEvent
    event = InstitutionalEvent(
        identity=identity,
        subject_name="Programming for Problem Solving",
        projections=projection,
        occupancy_binding=binding
    )
    
    assert event.id == identity.canonical_id
    
    # 4. Assert Capacity Violations raise validation errors
    invalid_room_proj = RoomProjection(
        required_room_type="LECTURE_HALL",
        capacity_demanded=100,  # Total cohort size is 120, this should fail!
    )
    
    with pytest.raises(ValidationError):
        EventProjection(
            faculty_projections=[fac_proj],
            section_projections=cohort_projs,
            room_projection=invalid_room_proj
        )

def test_canonical_event_id_mismatches():
    identity = EventIdentity(
        subject_code="26CSE1001J",
        class_type=ClassType.THEORY,
        cohort_ids={"sec_aiml_a", "sec_aiml_b"},
        faculty_ids={"fac_kannan"},
        sequence_index=0
    )
    
    fac_proj = FacultyProjection(
        faculty_id="fac_different_instructor", # Mismatch!
        name="Dr. Unknown",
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
        weekly_frequency=3
    )
    
    # Construction must fail because instructor set in identity does not match projection instructor ID
    with pytest.raises(ValidationError):
        InstitutionalEvent(
            identity=identity,
            subject_name="Programming for Problem Solving",
            projections=projection,
            occupancy_binding=binding
        )
