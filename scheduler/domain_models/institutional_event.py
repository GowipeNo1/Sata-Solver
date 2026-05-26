from dataclasses import dataclass, field, asdict
from typing import List, Literal, Optional, Dict, Any

@dataclass(frozen=True)
class InstitutionalEvent:
    """
    Canonical InstitutionalEvent represents the single source of truth for a scheduling block.
    This model is immutable after initialization, serializable, and hashable.
    """
    event_id: str
    course_code: str
    course_name: str
    participating_cohorts: List[str]
    faculty_ids: List[str]
    duration_slots: int
    required_room_type: Optional[str]
    requires_lab: bool
    session_type: Literal["LECTURE", "LAB", "SEMINAR", "WORKSHOP"]
    recurrence_pattern: Optional[str]
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        # Enforce validation on initialization
        self.validate()

    def validate(self) -> None:
        """
        Validates the semantic state of the event attributes.
        Raises ValueError if any constraints are violated.
        """
        if not self.event_id or not isinstance(self.event_id, str):
            raise ValueError("event_id must be a non-empty string.")
        if not self.course_code or not isinstance(self.course_code, str):
            raise ValueError("course_code must be a non-empty string.")
        if not self.course_name or not isinstance(self.course_name, str):
            raise ValueError("course_name must be a non-empty string.")
            
        if not isinstance(self.participating_cohorts, list) or len(self.participating_cohorts) == 0:
            raise ValueError("participating_cohorts must be a non-empty list of strings.")
        for cohort in self.participating_cohorts:
            if not isinstance(cohort, str) or not cohort.strip():
                raise ValueError("All participating cohorts must be non-empty strings.")
                
        if not isinstance(self.faculty_ids, list) or len(self.faculty_ids) == 0:
            raise ValueError("faculty_ids must be a non-empty list of strings.")
        for faculty_id in self.faculty_ids:
            if not isinstance(faculty_id, str) or not faculty_id.strip():
                raise ValueError("All faculty_ids must be non-empty strings.")
                
        if not isinstance(self.duration_slots, int) or self.duration_slots <= 0:
            raise ValueError("duration_slots must be a positive integer.")
            
        if self.required_room_type is not None and not isinstance(self.required_room_type, str):
            raise ValueError("required_room_type must be a string or None.")
            
        if not isinstance(self.requires_lab, bool):
            raise ValueError("requires_lab must be a boolean.")
            
        valid_sessions = {"LECTURE", "LAB", "SEMINAR", "WORKSHOP"}
        if self.session_type not in valid_sessions:
            raise ValueError(f"session_type must be one of {valid_sessions}.")
            
        if self.recurrence_pattern is not None and not isinstance(self.recurrence_pattern, str):
            raise ValueError("recurrence_pattern must be a string or None.")
            
        if not isinstance(self.metadata, dict):
            raise ValueError("metadata must be a dictionary.")

    def to_dict(self) -> Dict[str, Any]:
        """
        Serializes the InstitutionalEvent object to a dictionary.
        """
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "InstitutionalEvent":
        """
        Deserializes a dictionary into a validated InstitutionalEvent object.
        """
        cohorts = list(data.get("participating_cohorts", []))
        faculties = list(data.get("faculty_ids", []))
        metadata = dict(data.get("metadata", {}))
        return cls(
            event_id=data["event_id"],
            course_code=data["course_code"],
            course_name=data["course_name"],
            participating_cohorts=cohorts,
            faculty_ids=faculties,
            duration_slots=int(data["duration_slots"]),
            required_room_type=data.get("required_room_type"),
            requires_lab=bool(data.get("requires_lab", False)),
            session_type=data["session_type"],
            recurrence_pattern=data.get("recurrence_pattern"),
            metadata=metadata
        )

    def __hash__(self) -> int:
        """
        Enforce hash-safe identity based on the unique event_id coordinate.
        """
        return hash(self.event_id)

    def __eq__(self, other: Any) -> bool:
        """
        Equality check based on unique event_id coordinate.
        """
        if not isinstance(other, InstitutionalEvent):
            return NotImplemented
        return self.event_id == other.event_id


class InstitutionalEventRegistry:
    """
    In-memory registry to register and query canonical InstitutionalEvent models.
    Provides indexing by cohort, faculty, and course code, and duplicate detection.
    """
    def __init__(self):
        self._events: Dict[str, InstitutionalEvent] = {}

    def register(self, event: InstitutionalEvent) -> None:
        """
        Registers an InstitutionalEvent.
        Raises ValueError if the ID is already registered or if a semantic duplicate exists.
        """
        if not isinstance(event, InstitutionalEvent):
            raise TypeError("Only InstitutionalEvent instances can be registered.")
            
        if event.event_id in self._events:
            raise ValueError(f"An event with ID '{event.event_id}' is already registered.")

        # Detect semantic identity duplication
        duplicate = self.detect_duplicate_identity(event)
        if duplicate:
            raise ValueError(
                f"Semantic duplication detected! Event '{event.event_id}' has the same "
                f"logical coordinates as existing event '{duplicate.event_id}'."
            )
            
        self._events[event.event_id] = event

    def get_by_id(self, event_id: str) -> Optional[InstitutionalEvent]:
        """
        Retrieves a registered event by its unique ID.
        """
        return self._events.get(event_id)

    def get_by_cohort(self, cohort_id: str) -> List[InstitutionalEvent]:
        """
        Retrieves all registered events associated with a cohort ID.
        """
        return [e for e in self._events.values() if cohort_id in e.participating_cohorts]

    def get_by_faculty(self, faculty_id: str) -> List[InstitutionalEvent]:
        """
        Retrieves all registered events assigned to a faculty ID.
        """
        return [e for e in self._events.values() if faculty_id in e.faculty_ids]

    def get_by_course(self, course_code: str) -> List[InstitutionalEvent]:
        """
        Retrieves all registered events for a course code.
        """
        return [e for e in self._events.values() if e.course_code == course_code]

    def detect_duplicate_identity(self, event: InstitutionalEvent) -> Optional[InstitutionalEvent]:
        """
        Detects if another registered event shares the same logical coordinates:
        (same course_code, session_type, participating_cohorts, and faculty_ids).
        Returns the duplicate event, or None if unique.
        """
        target_cohorts = set(event.participating_cohorts)
        target_faculty = set(event.faculty_ids)
        
        for existing in self._events.values():
            if existing.event_id == event.event_id:
                continue
            if (existing.course_code == event.course_code and
                existing.session_type == event.session_type and
                existing.recurrence_pattern == event.recurrence_pattern and
                set(existing.participating_cohorts) == target_cohorts and
                set(existing.faculty_ids) == target_faculty):
                return existing
        return None

    def get_all_events(self) -> List[InstitutionalEvent]:
        """
        Returns all registered events.
        """
        return list(self._events.values())
