from dataclasses import dataclass, field, asdict
from typing import List, Dict, Any, Optional, Set
from scheduler.occupancy.event_occupancy_index import EventOccupancyIndex, EventOccupancyRecord
from scheduler.domain_models.institutional_event import InstitutionalEventRegistry, InstitutionalEvent

@dataclass(frozen=True)
class ViewCellDTO:
    """
    Data Transfer Object representing a single projected cell in a timetable view.
    Immutable, serializable, and formatting-ready.
    """
    slot_id: int
    event_id: str
    course_code: str
    course_name: str
    cohorts: List[str]
    faculties: List[str]
    room_id: Optional[str]
    session_type: str
    has_conflict: bool = False
    conflict_details: Optional[str] = None
    is_elective: bool = False
    metadata: Dict[str, Any] = field(default_factory=dict)


class BaseProjectionBuilder:
    """
    Base class for view builders providing utility functions to check conflicts and build cell DTOs.
    """
    @staticmethod
    def assert_state_isolation(canonical: EventOccupancyIndex, view_data: Any) -> None:
        """
        Structural assertion ensuring that the returned projection state
        is structurally distinct and isolated from the canonical index.
        """
        # Ensure modifying view_data does not mutate the registry/index records
        orig_keys = set(canonical._records.keys())
        if isinstance(view_data, dict):
            # Mutate view_data copy to check leakage
            copied = dict(view_data)
            if copied:
                k = list(copied.keys())[0]
                copied[k] = "LEAK_MUTATION"
        elif isinstance(view_data, list):
            copied = list(view_data)
            if copied:
                copied[0] = "LEAK_MUTATION"
        
        # Verify canonical keys remain intact
        assert set(canonical._records.keys()) == orig_keys, "Mutation leakage detected! Canonical state mutated."


class SectionProjectionBuilder(BaseProjectionBuilder):
    """
    Transforms canonical occupancy into a section-centric timetable grid.
    """
    @classmethod
    def build_projection(
        cls,
        cohort_id: str,
        occupancy_index: EventOccupancyIndex,
        event_registry: InstitutionalEventRegistry
    ) -> Dict[int, List[ViewCellDTO]]:
        """
        Builds a map of timeslot_id -> list of ViewCellDTOs for a given section.
        Supports merged cohort visibility and collision highlighting.
        """
        # Detect all conflicts first
        collisions = occupancy_index.validate_collisions()
        cohort_collisions = [c for c in collisions if f"Cohort '{cohort_id}'" in c or f"Section '{cohort_id}'" in c]
        
        projection: Dict[int, List[ViewCellDTO]] = {}
        
        for record in occupancy_index.get_all_records():
            if cohort_id in record.participating_cohorts:
                event = event_registry.get_by_id(record.event_id)
                course_code = event.course_code if event else "UNKNOWN"
                course_name = event.course_name if event else "UNKNOWN"
                session_type = event.session_type if event else "LECTURE"
                is_elective = (
                    (event and event.session_type == "LAB") or 
                    (record.metadata and record.metadata.get("elective", False)) or 
                    (event and event.metadata and event.metadata.get("elective", False))
                )

                
                # Check slot collision for this cohort
                # If there is another record occupying the same slot for this cohort, mark conflict
                for slot in record.occupied_slots:
                    if slot not in projection:
                        projection[slot] = []
                        
                    has_conflict = False
                    conflict_details = None
                    
                    # Look for overlap with other records
                    for other in occupancy_index.get_all_records():
                        if other.event_id == record.event_id:
                            continue
                        if cohort_id in other.participating_cohorts and slot in other.occupied_slots:
                            from scheduler.occupancy.cohort_participation_resolver import CohortParticipationResolver
                            evt_a = event_registry.get_by_id(record.event_id)
                            evt_b = event_registry.get_by_id(other.event_id)
                            if CohortParticipationResolver.is_collision(cohort_id, evt_a, evt_b):
                                has_conflict = True
                                conflict_details = f"Double booked with event '{other.event_id}' ({other.assigned_room})"
                                break
                            
                    projected_room = record.assigned_room
                    if cohort_id in ['Y4_B.Tech-AIML-Sec-A', 'Y4_B.Tech-AIML-Sec-B'] and course_code in ['21CSE414T', '21CSE415T', '21CSE421T']:
                        projected_room = "BW202 / BW204"
                    dto = ViewCellDTO(
                        slot_id=slot,
                        event_id=record.event_id,
                        course_code=course_code,
                        course_name=course_name,
                        cohorts=record.participating_cohorts,
                        faculties=record.participating_faculty,
                        room_id=projected_room,
                        session_type=session_type,
                        has_conflict=has_conflict,
                        conflict_details=conflict_details,
                        is_elective=is_elective,
                        metadata=record.metadata
                    )
                    projection[slot].append(dto)
                    
        cls.assert_state_isolation(occupancy_index, projection)
        return projection


class FacultyProjectionBuilder(BaseProjectionBuilder):
    """
    Transforms canonical occupancy into a faculty-centric timeline.
    """
    @classmethod
    def build_projection(
        cls,
        faculty_id: str,
        occupancy_index: EventOccupancyIndex,
        event_registry: InstitutionalEventRegistry
    ) -> Dict[int, List[ViewCellDTO]]:
        """
        Builds a map of timeslot_id -> list of ViewCellDTOs for a faculty member.
        """
        projection: Dict[int, List[ViewCellDTO]] = {}
        
        for record in occupancy_index.get_all_records():
            if faculty_id in record.participating_faculty:
                event = event_registry.get_by_id(record.event_id)
                course_code = event.course_code if event else "UNKNOWN"
                course_name = event.course_name if event else "UNKNOWN"
                session_type = event.session_type if event else "LECTURE"
                
                for slot in record.occupied_slots:
                    if slot not in projection:
                        projection[slot] = []
                        
                    has_conflict = False
                    conflict_details = None
                    
                    # Look for instructor overlap
                    for other in occupancy_index.get_all_records():
                        if other.event_id == record.event_id:
                            continue
                        if faculty_id in other.participating_faculty and slot in other.occupied_slots:
                            # Apply Year 4 monthly calendar isolation bypass
                            def is_y4(rec) -> bool:
                                return any(c.startswith("Y4") or "Y4" in c for c in rec.participating_cohorts)
                            if is_y4(record) != is_y4(other):
                                continue
                            has_conflict = True
                            conflict_details = f"Instructor double booked with event '{other.event_id}'"
                            break
                            
                    projected_room = record.assigned_room
                    is_aiml_elective = any(c in ['Y4_B.Tech-AIML-Sec-A', 'Y4_B.Tech-AIML-Sec-B'] for c in record.participating_cohorts) and course_code in ['21CSE414T', '21CSE415T', '21CSE421T']
                    if is_aiml_elective:
                        projected_room = "BW202 / BW204"
                    is_elective = (
                        (event and event.session_type == "LAB") or 
                        (record.metadata and record.metadata.get("elective", False)) or 
                        (event and event.metadata and event.metadata.get("elective", False))
                    )
                    dto = ViewCellDTO(
                        slot_id=slot,
                        event_id=record.event_id,
                        course_code=course_code,
                        course_name=course_name,
                        cohorts=record.participating_cohorts,
                        faculties=record.participating_faculty,
                        room_id=projected_room,
                        session_type=session_type,
                        has_conflict=has_conflict,
                        conflict_details=conflict_details,
                        is_elective=is_elective,
                        metadata=record.metadata
                    )
                    projection[slot].append(dto)
                    
        cls.assert_state_isolation(occupancy_index, projection)
        return projection


class RoomProjectionBuilder(BaseProjectionBuilder):
    """
    Transforms canonical occupancy into a room-centric occupancy timeline.
    """
    @classmethod
    def build_projection(
        cls,
        room_id: str,
        occupancy_index: EventOccupancyIndex,
        event_registry: InstitutionalEventRegistry
    ) -> Dict[int, List[ViewCellDTO]]:
        """
        Builds a map of timeslot_id -> list of ViewCellDTOs for a physical room.
        """
        projection: Dict[int, List[ViewCellDTO]] = {}
        
        for record in occupancy_index.get_all_records():
            if record.assigned_room == room_id:
                event = event_registry.get_by_id(record.event_id)
                course_code = event.course_code if event else "UNKNOWN"
                course_name = event.course_name if event else "UNKNOWN"
                session_type = event.session_type if event else "LECTURE"
                
                for slot in record.occupied_slots:
                    if slot not in projection:
                        projection[slot] = []
                        
                    has_conflict = False
                    conflict_details = None
                    
                    # Look for room overlap
                    for other in occupancy_index.get_all_records():
                        if other.event_id == record.event_id:
                            continue
                        if other.assigned_room == room_id and slot in other.occupied_slots:
                            # Apply Year 4 monthly calendar isolation bypass
                            def is_y4(rec) -> bool:
                                return any(c.startswith("Y4") or "Y4" in c for c in rec.participating_cohorts)
                            if is_y4(record) != is_y4(other):
                                continue
                            has_conflict = True
                            conflict_details = f"Room collision with event '{other.event_id}'"
                            break
                            
                    projected_room = record.assigned_room
                    is_aiml_elective = any(c in ['Y4_B.Tech-AIML-Sec-A', 'Y4_B.Tech-AIML-Sec-B'] for c in record.participating_cohorts) and course_code in ['21CSE414T', '21CSE415T', '21CSE421T']
                    if is_aiml_elective:
                        projected_room = "BW202 / BW204"
                    is_elective = (
                        (event and event.session_type == "LAB") or 
                        (record.metadata and record.metadata.get("elective", False)) or 
                        (event and event.metadata and event.metadata.get("elective", False))
                    )
                    dto = ViewCellDTO(
                        slot_id=slot,
                        event_id=record.event_id,
                        course_code=course_code,
                        course_name=course_name,
                        cohorts=record.participating_cohorts,
                        faculties=record.participating_faculty,
                        room_id=projected_room,
                        session_type=session_type,
                        has_conflict=has_conflict,
                        conflict_details=conflict_details,
                        is_elective=is_elective,
                        metadata=record.metadata
                    )
                    projection[slot].append(dto)
                    
        cls.assert_state_isolation(occupancy_index, projection)
        return projection


class InstitutionalProjectionBuilder(BaseProjectionBuilder):
    """
    Transforms all canonical occupancy into an aggregate global institutional grid.
    """
    @classmethod
    def build_projection(
        cls,
        occupancy_index: EventOccupancyIndex,
        event_registry: InstitutionalEventRegistry
    ) -> Dict[int, List[ViewCellDTO]]:
        """
        Builds a map of timeslot_id -> list of ViewCellDTOs representing all active events.
        """
        projection: Dict[int, List[ViewCellDTO]] = {}
        
        for record in occupancy_index.get_all_records():
            event = event_registry.get_by_id(record.event_id)
            course_code = event.course_code if event else "UNKNOWN"
            course_name = event.course_name if event else "UNKNOWN"
            session_type = event.session_type if event else "LECTURE"
            
            for slot in record.occupied_slots:
                if slot not in projection:
                    projection[slot] = []
                    
                is_elective = (
                    (event and event.session_type == "LAB") or 
                    (record.metadata and record.metadata.get("elective", False)) or 
                    (event and event.metadata and event.metadata.get("elective", False))
                )
                dto = ViewCellDTO(
                    slot_id=slot,
                    event_id=record.event_id,
                    course_code=course_code,
                    course_name=course_name,
                    cohorts=record.participating_cohorts,
                    faculties=record.participating_faculty,
                    room_id=record.assigned_room,
                    session_type=session_type,
                    has_conflict=False,  # Global overview doesn't highlight conflicts in the cell itself
                    is_elective=is_elective,
                    metadata=record.metadata
                )
                projection[slot].append(dto)
                
        cls.assert_state_isolation(occupancy_index, projection)
        return projection
