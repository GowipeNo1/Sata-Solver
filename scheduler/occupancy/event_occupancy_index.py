from dataclasses import dataclass, field
from typing import List, Set, Dict, Any, Optional

@dataclass(frozen=True)
class EventOccupancyRecord:
    """
    Represents the canonical occupancy record for an event.
    Contains event identifiers, assigned temporal slot, assigned spatial room,
    and lists of participating cohorts and faculty.
    """
    event_id: str
    assigned_timeslot: int  # The starting slot ID of the assignment
    duration_slots: int     # The number of slots the event occupies
    assigned_room: Optional[str]
    participating_cohorts: List[str]
    participating_faculty: List[str]
    metadata: Dict[str, Any] = field(default_factory=dict)

    @property
    def occupied_slots(self) -> List[int]:
        """
        Returns a list of all sequential timeslot IDs occupied by this assignment.
        """
        return list(range(self.assigned_timeslot, self.assigned_timeslot + self.duration_slots))


class EventOccupancyIndex:
    """
    Serves as the Single Source of Truth for resource occupancy in the timetable system.
    Stores events and dynamically projects them into Section, Faculty, and Room views.
    Ensures that a single event corresponds to a single occupancy truth.
    """
    def __init__(self):
        self._records: Dict[str, EventOccupancyRecord] = {}

    def add_record(self, record: EventOccupancyRecord) -> None:
        """
        Registers a new EventOccupancyRecord.
        Asserts event uniqueness: raises ValueError if an event ID is registered twice.
        """
        if not isinstance(record, EventOccupancyRecord):
            raise TypeError("Only EventOccupancyRecord instances can be added.")
            
        if record.event_id in self._records:
            raise ValueError(
                f"Double booking / duplication error: Event '{record.event_id}' "
                f"already has an occupancy record in the index."
            )
        self._records[record.event_id] = record

    def get_record(self, event_id: str) -> Optional[EventOccupancyRecord]:
        """
        Retrieves the occupancy record for an event ID.
        """
        return self._records.get(event_id)

    def get_all_records(self) -> List[EventOccupancyRecord]:
        """
        Returns all registered occupancy records.
        """
        return list(self._records.values())

    def build_section_projection(self) -> Dict[str, Dict[int, str]]:
        """
        Generates derived section timelines.
        Returns a mapping of section_id -> {timeslot_id: event_id}.
        """
        projection: Dict[str, Dict[int, str]] = {}
        for record in self._records.values():
            for cohort in record.participating_cohorts:
                if cohort not in projection:
                    projection[cohort] = {}
                for slot in record.occupied_slots:
                    # Do not raise here; allow downstream collision validation to report it.
                    projection[cohort][slot] = record.event_id
        return projection

    def build_faculty_projection(self) -> Dict[str, Dict[int, str]]:
        """
        Generates derived faculty timelines.
        Returns a mapping of faculty_id -> {timeslot_id: event_id}.
        """
        projection: Dict[str, Dict[int, str]] = {}
        for record in self._records.values():
            for faculty in record.participating_faculty:
                if faculty not in projection:
                    projection[faculty] = {}
                for slot in record.occupied_slots:
                    projection[faculty][slot] = record.event_id
        return projection

    def build_room_projection(self) -> Dict[str, Dict[int, str]]:
        """
        Generates derived room timelines.
        Returns a mapping of room_id -> {timeslot_id: event_id}.
        """
        projection: Dict[str, Dict[int, str]] = {}
        for record in self._records.values():
            if record.assigned_room:
                room = record.assigned_room
                if room not in projection:
                    projection[room] = {}
                for slot in record.occupied_slots:
                    projection[room][slot] = record.event_id
        return projection

    def validate_collisions(self, registry: Optional[Any] = None) -> List[str]:
        """
        Validates overlap and double bookings for sections, faculty, and rooms.
        Returns a list of detailed error descriptions if collisions are detected.
        """
        errors = []
        
        def is_y4_record(rec) -> bool:
            return any(c.startswith("Y4") or "Y4" in c for c in rec.participating_cohorts)

        # 1. Section collision detection
        section_slots: Dict[str, Dict[int, str]] = {}
        for record in self._records.values():
            for cohort in record.participating_cohorts:
                if cohort not in section_slots:
                    section_slots[cohort] = {}
                for slot in record.occupied_slots:
                    if slot in section_slots[cohort]:
                        # Check if it is a real collision using CohortParticipationResolver
                        is_real_collision = True
                        if registry:
                            from scheduler.occupancy.cohort_participation_resolver import CohortParticipationResolver
                            evt_a = registry.get_by_id(section_slots[cohort][slot])
                            evt_b = registry.get_by_id(record.event_id)
                            is_real_collision = CohortParticipationResolver.is_collision(cohort, evt_a, evt_b)
                        
                        if is_real_collision:
                            errors.append(
                                f"Section Overlap! Cohort '{cohort}' is double booked at slot {slot} "
                                f"between event '{section_slots[cohort][slot]}' and event '{record.event_id}'."
                            )
                    else:
                        section_slots[cohort][slot] = record.event_id

        # 2. Faculty collision detection
        faculty_slots: Dict[str, Dict[int, str]] = {}
        for record in self._records.values():
            for fac in record.participating_faculty:
                if fac not in faculty_slots:
                    faculty_slots[fac] = {}
                for slot in record.occupied_slots:
                    if slot in faculty_slots[fac]:
                        other_record = self._records.get(faculty_slots[fac][slot])
                        if other_record and (is_y4_record(record) != is_y4_record(other_record)):
                            # One Y4 and one Y1-Y3 event - no monthly overlap, so no collision!
                            continue
                        errors.append(
                            f"Faculty Overlap! Instructor '{fac}' is double booked at slot {slot} "
                            f"between event '{faculty_slots[fac][slot]}' and event '{record.event_id}'."
                        )
                    else:
                        faculty_slots[fac][slot] = record.event_id

        # 3. Room collision detection
        room_slots: Dict[str, Dict[int, str]] = {}
        for record in self._records.values():
            if record.assigned_room:
                room = record.assigned_room
                if room not in room_slots:
                    room_slots[room] = {}
                for slot in record.occupied_slots:
                    if slot in room_slots[room]:
                        other_record = self._records.get(room_slots[room][slot])
                        if other_record and (is_y4_record(record) != is_y4_record(other_record)):
                            # One Y4 and one Y1-Y3 event - no monthly overlap, so no collision!
                            continue
                            
                        # Apply the same elective-aware bypass as section collision detection
                        is_real_collision = True
                        if registry:
                            from scheduler.occupancy.cohort_participation_resolver import CohortParticipationResolver
                            evt_a = registry.get_by_id(room_slots[room][slot])
                            evt_b = registry.get_by_id(record.event_id)
                            # If both events are electives and no cohort truly collides, skip
                            if evt_a and evt_b:
                                shared_cohorts = set(evt_a.participating_cohorts) & set(evt_b.participating_cohorts)
                                if shared_cohorts:
                                    cohort_sample = next(iter(shared_cohorts))
                                    is_real_collision = CohortParticipationResolver.is_collision(cohort_sample, evt_a, evt_b)
                                else:
                                    # Different cohorts in same room — real room conflict
                                    is_real_collision = True

                        if is_real_collision:
                            errors.append(
                                f"Room Overlap! Room '{room}' is double booked at slot {slot} "
                                f"between event '{room_slots[room][slot]}' and event '{record.event_id}'."
                            )
                    else:
                        room_slots[room][slot] = record.event_id

        return errors

