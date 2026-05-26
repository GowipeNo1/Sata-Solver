import hashlib
import json
from typing import Dict, Any, List, Optional
from scheduler.occupancy.event_occupancy_index import EventOccupancyIndex
from scheduler.rendering.projection_builders import ViewCellDTO

class ProjectionDivergenceError(Exception):
    """
    Raised when derived projections diverge from the canonical occupancy truth.
    """
    pass


class ProjectionConsistencyValidator:
    """
    Validates post-solve projection views against the canonical EventOccupancyIndex.
    Ensures projection integrity, stale view detection, and prevents duplicate event rendering.
    """
    
    @staticmethod
    def calculate_projection_hash(projection_views: Any) -> str:
        """
        Calculates a deterministic MD5 hash of the projection views for consistency tracking.
        """
        # Convert DTOs to dictionaries for serialization
        def serialize_helper(obj: Any) -> Any:
            if hasattr(obj, "to_dict"):
                return obj.to_dict()
            if isinstance(obj, ViewCellDTO):
                # dataclass asdict
                from dataclasses import asdict
                return asdict(obj)
            if isinstance(obj, dict):
                return {str(k): serialize_helper(v) for k, v in obj.items()}
            if isinstance(obj, list) or isinstance(obj, tuple) or isinstance(obj, set):
                return [serialize_helper(i) for i in obj]
            return str(obj)

        serialized = json.dumps(serialize_helper(projection_views), sort_keys=True)
        return hashlib.md5(serialized.encode()).hexdigest()

    @classmethod
    def validate_projection_integrity(
        cls,
        occupancy_index: EventOccupancyIndex,
        section_views: Dict[str, Dict[int, List[ViewCellDTO]]],
        faculty_views: Dict[str, Dict[int, List[ViewCellDTO]]],
        room_views: Dict[str, Dict[int, List[ViewCellDTO]]],
        original_hash: Optional[str] = None
    ) -> bool:
        """
        Main validator engine running all consistency checks.
        """
        # 1. Hash verification (Detect Stale Projection or Mutated States)
        if original_hash:
            current_views = {
                "sections": section_views,
                "faculties": faculty_views,
                "rooms": room_views
            }
            current_hash = cls.calculate_projection_hash(current_views)
            if current_hash != original_hash:
                raise ProjectionDivergenceError("Stale Projection detected! Hash validation failed, indicating projection state mutation.")

        # Gather all event slots from occupancy truth
        # (resource, slot) -> event_id
        cohort_truth = {}
        faculty_truth = {}
        room_truth = {}
        
        for record in occupancy_index.get_all_records():
            for slot in record.occupied_slots:
                # Cohorts
                for cohort in record.participating_cohorts:
                    cohort_truth.setdefault((cohort, slot), set()).add(record.event_id)
                # Faculty
                for fac in record.participating_faculty:
                    faculty_truth.setdefault((fac, slot), set()).add(record.event_id)
                # Rooms
                if record.assigned_room:
                    room_truth.setdefault((record.assigned_room, slot), set()).add(record.event_id)

        # 2. Section Projection Alignment Check
        for cohort_id, slots_grid in section_views.items():
            for slot, cells in slots_grid.items():
                # Detect duplicate rendered events inside the same slot
                seen_events = set()
                for cell in cells:
                    if cell.event_id in seen_events:
                        raise ProjectionDivergenceError(
                            f"Duplicated rendered event detected for cohort '{cohort_id}' "
                            f"at slot {slot}: Event '{cell.event_id}' rendered multiple times."
                        )
                    seen_events.add(cell.event_id)
                    
                    # Verify alignment with occupancy truth
                    truth_event_ids = cohort_truth.get((cohort_id, slot), set())
                    if cell.event_id not in truth_event_ids:
                        raise ProjectionDivergenceError(
                            f"Section View divergence! Cohort '{cohort_id}' slot {slot} "
                            f"renders event '{cell.event_id}' but occupancy registry does not contain it."
                        )

        # 3. Faculty Projection Alignment Check
        for faculty_id, slots_grid in faculty_views.items():
            for slot, cells in slots_grid.items():
                seen_events = set()
                for cell in cells:
                    if cell.event_id in seen_events:
                        raise ProjectionDivergenceError(
                            f"Duplicated rendered event detected for instructor '{faculty_id}' "
                            f"at slot {slot}: Event '{cell.event_id}' rendered multiple times."
                        )
                    seen_events.add(cell.event_id)
                    
                    truth_event_ids = faculty_truth.get((faculty_id, slot), set())
                    if cell.event_id not in truth_event_ids:
                        raise ProjectionDivergenceError(
                            f"Faculty View divergence! Instructor '{faculty_id}' slot {slot} "
                            f"renders event '{cell.event_id}' but occupancy registry does not contain it."
                        )

        # 4. Room Projection Alignment Check
        for room_id, slots_grid in room_views.items():
            for slot, cells in slots_grid.items():
                seen_events = set()
                for cell in cells:
                    if cell.event_id in seen_events:
                        raise ProjectionDivergenceError(
                            f"Duplicated rendered event detected for room '{room_id}' "
                            f"at slot {slot}: Event '{cell.event_id}' rendered multiple times."
                        )
                    seen_events.add(cell.event_id)
                    
                    truth_event_ids = room_truth.get((room_id, slot), set())
                    if cell.event_id not in truth_event_ids:
                        raise ProjectionDivergenceError(
                            f"Room View divergence! Room '{room_id}' slot {slot} "
                            f"renders event '{cell.event_id}' but occupancy registry does not contain it."
                        )

        # 5. Check for orphans: verify no cell points to non-existent occupancy
        for cohort_id, slots_grid in section_views.items():
            for slot, cells in slots_grid.items():
                for cell in cells:
                    record = occupancy_index.get_record(cell.event_id)
                    if not record:
                        raise ProjectionDivergenceError(
                            f"Orphan projection entry detected! Cell for event '{cell.event_id}' "
                            f"at slot {slot} has no matching record in the canonical EventOccupancyIndex."
                        )

        return True

    @classmethod
    def generate_integrity_report(
        cls,
        occupancy_index: EventOccupancyIndex,
        section_views: Dict[str, Dict[int, List[ViewCellDTO]]],
        faculty_views: Dict[str, Dict[int, List[ViewCellDTO]]],
        room_views: Dict[str, Dict[int, List[ViewCellDTO]]]
    ) -> str:
        """
        Outputs integrity trace report.
        """
        try:
            cls.validate_projection_integrity(occupancy_index, section_views, faculty_views, room_views)
            return "PROJECTION INTEGRITY REPORT: 100% Consistent. Projections are pure derived state."
        except ProjectionDivergenceError as e:
            return f"PROJECTION INTEGRITY REPORT: DIVERGENT / STALE\n    Error details: {str(e)}"
