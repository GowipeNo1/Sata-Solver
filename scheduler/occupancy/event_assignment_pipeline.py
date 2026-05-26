from typing import List, Dict, Any, Optional
from scheduler.occupancy.event_occupancy_index import EventOccupancyIndex, EventOccupancyRecord
from scheduler.domain_models.institutional_event import InstitutionalEvent, InstitutionalEventRegistry

class PipelineCommitError(Exception):
    """
    Raised when an atomic commit in the EventAssignmentPipeline fails and is rolled back.
    """
    pass


class EventAssignmentPipeline:
    """
    The sole transition layer from solver output assignments to canonical institutional occupancy.
    Guarantees atomic transactions: if any assignment is invalid or overlaps,
    the entire transaction is rolled back, preserving structural consistency.
    """
    def __init__(
        self,
        registry: InstitutionalEventRegistry,
        occupancy_index: EventOccupancyIndex,
        periods_per_day: int = 8,
        total_slots: int = 40
    ):
        self.registry = registry
        self.occupancy_index = occupancy_index
        self.periods_per_day = periods_per_day
        self.total_slots = total_slots

    def commit_assignments(self, assignments: List[Dict[str, Any]]) -> None:
        """
        Commits a batch of solver assignments atomically.
        Inputs format:
            assignments = [
                {"event_id": "EVT:...", "assigned_timeslot": 0, "assigned_room": "RM101"},
                ...
            ]
        """
        if not assignments:
            return

        added_event_ids: List[str] = []
        
        try:
            for assign in assignments:
                # Validate input presence
                if "event_id" not in assign or "assigned_timeslot" not in assign:
                    raise PipelineCommitError("Missing required assignment fields: 'event_id' or 'assigned_timeslot'.")
                    
                event_id = assign["event_id"]
                start_slot = assign["assigned_timeslot"]
                room_id = assign.get("assigned_room")
                
                # Fetch canonical event definition
                event = self.registry.get_by_id(event_id)
                if not event:
                    raise PipelineCommitError(f"Canonical event '{event_id}' not found in the registry.")
                
                duration = event.duration_slots
                cohorts = event.participating_cohorts
                faculty = event.faculty_ids
                
                # 1. Prevent duplicate assignments in this batch or index
                if event_id in self.occupancy_index._records or event_id in added_event_ids:
                    raise PipelineCommitError(f"Duplicate assignment attempt: Event '{event_id}' is already committed.")

                # 2. Pre-validate duration continuity and boundary constraints
                if start_slot < 0 or start_slot + duration > self.total_slots:
                    raise PipelineCommitError(
                        f"Duration continuity violation: Event '{event_id}' scheduled "
                        f"outside total slots range [0, {self.total_slots}]."
                    )
                    
                # Day spillover check
                start_day_offset = start_slot % self.periods_per_day
                if start_day_offset + duration > self.periods_per_day:
                    raise PipelineCommitError(
                        f"Day boundary spillover: Event '{event_id}' of duration {duration} "
                        f"spills over day boundary at slot {start_slot}."
                    )

                # 3. Recurrence and Day Spread validity checks
                # If another event for the same course code exists, check they do not overlap days
                # unless daily recurrence is explicitly configured.
                event_day = start_slot // self.periods_per_day
                for existing_rec in self.occupancy_index.get_all_records():
                    existing_event = self.registry.get_by_id(existing_rec.event_id)
                    if existing_event and existing_event.course_code == event.course_code:
                        shared_cohorts = set(existing_event.participating_cohorts).intersection(event.participating_cohorts)
                        if shared_cohorts:
                            existing_day = existing_rec.assigned_timeslot // self.periods_per_day
                            if existing_day == event_day and (not event.recurrence_pattern or not event.recurrence_pattern.startswith("OCCURRENCE")) and event.recurrence_pattern != "DAILY":
                                raise PipelineCommitError(
                                    f"Recurrence spread violation: Event '{event_id}' is scheduled on the same "
                                    f"day as another event of course '{event.course_code}' (Day {event_day}) for cohort '{list(shared_cohorts)[0]}'."
                                )

                # 4. Instantiate record and register temporary occupancy
                record = EventOccupancyRecord(
                    event_id=event_id,
                    assigned_timeslot=start_slot,
                    duration_slots=duration,
                    assigned_room=room_id,
                    participating_cohorts=cohorts,
                    participating_faculty=faculty,
                    metadata=assign.get("metadata", {})
                )
                
                self.occupancy_index.add_record(record)
                added_event_ids.append(event_id)
                
                # 5. Check cohort, faculty, and room overlap collision in index
                collisions = self.occupancy_index.validate_collisions(self.registry)
                if collisions:
                    raise PipelineCommitError(f"Collision check failed: {collisions[0]}")
                    
        except Exception as e:
            # Transaction Rollback: surgically remove any added records in this batch
            for eid in added_event_ids:
                if eid in self.occupancy_index._records:
                    del self.occupancy_index._records[eid]
            raise PipelineCommitError(f"Transaction rolled back: {str(e)}") from e
