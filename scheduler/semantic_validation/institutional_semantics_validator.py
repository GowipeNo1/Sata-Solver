from typing import List, Dict, Any, Optional
from scheduler.domain_models.canonical_ontology import InstitutionalEvent
from scheduler.domain_models.models import Faculty
from scheduler.semantic_validation.event_uniqueness_validator import EventUniquenessValidator
from scheduler.semantic_validation.projection_validator import ProjectionValidator
from scheduler.semantic_validation.synchronization_validator import SynchronizationValidator
from scheduler.semantic_validation.occupancy_validator import OccupancyValidator
from scheduler.semantic_validation.rendering_validator import RenderingValidator
from scheduler.semantic_validation.faculty_consistency_validator import FacultyConsistencyValidator

class InstitutionalSemanticsValidator:
    """
    Unified coordinator orchestrates the sub-validators of the Semantic Integrity Kernel,
    computing telemetry metric scores and issuing final clearance reports.
    """
    def __init__(
        self,
        events: List[InstitutionalEvent],
        faculties: List[Faculty],
        periods_per_day: int,
        days_per_week: int,
        rooms: Optional[List[Any]] = None
    ):
        self.events = events
        self.faculties = faculties
        self.periods_per_day = periods_per_day
        self.days_per_week = days_per_week
        self.rooms = rooms or []
        self.events_dict = {e.id: e for e in events}

    def evaluate_schedule_telemetry(
        self,
        solved_assignments: Dict[str, Dict[str, Any]],
        instances_duration: Dict[str, int],
        sync_groups: List[List[str]],
        section_grids: Dict[str, List[List[str]]]
    ) -> Dict[str, Any]:
        """
        Executes multi-stage assertions and calculates metrics.
        Returns a dictionary of telemetry scores.
        """
        # 1. Uniqueness check
        duplicate_count = EventUniquenessValidator.validate_uniqueness(self.events)
        uniqueness_score = 0.0 if duplicate_count > 0 else 1.0

        # 2. Projection integrity check
        proj_score = ProjectionValidator.validate_projections(self.events)

        # 3. Synchronization lockstep check
        sync_score = SynchronizationValidator.validate_synchronization(
            solved_assignments=solved_assignments,
            sync_groups=sync_groups
        )

        # 4. Occupancy check (includes room capacity/type checks if rooms are provided)
        occ_score = OccupancyValidator.validate_occupancy(
            solved_assignments=solved_assignments,
            events_dict=self.events_dict,
            instances_duration=instances_duration,
            rooms=self.rooms
        )

        # 5. Rendering check (includes phantom cell checks)
        render_score = RenderingValidator.validate_rendering_alignment(
            solved_assignments=solved_assignments,
            events_dict=self.events_dict,
            instances_duration=instances_duration,
            section_grids=section_grids,
            periods_per_day=self.periods_per_day
        )

        # 6. Faculty check (includes daily load and unavailable windows checks)
        fac_score = FacultyConsistencyValidator.validate_faculty_consistency(
            solved_assignments=solved_assignments,
            events_dict=self.events_dict,
            instances_duration=instances_duration,
            faculties=self.faculties,
            periods_per_day=self.periods_per_day
        )

        # Compute Global Semantic Integrity Score (0.0 to 100.0)
        # Average of uniqueness, projection, sync, occupancy, rendering, and faculty scores
        sub_scores = [uniqueness_score, proj_score, sync_score, occ_score, render_score, fac_score]
        avg_score = (sum(sub_scores) / len(sub_scores)) * 100.0

        return {
            "semantic_integrity_score": avg_score,
            "projection_synchronization_score": proj_score * 100.0,
            "occupancy_consistency_score": occ_score * 100.0,
            "rendering_consistency_score": render_score * 100.0,
            "duplicate_event_count": duplicate_count,
            "faculty_load_score": fac_score * 100.0,
            "sync_alignment_score": sync_score * 100.0,
            "uniqueness_score": uniqueness_score * 100.0
        }

