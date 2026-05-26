from typing import List
from scheduler.domain_models.canonical_ontology import InstitutionalEvent

class ProjectionValidationError(Exception):
    pass

class ProjectionValidator:
    """
    Verifies that resource projection lists match the ids defined in EventIdentity.
    """
    @staticmethod
    def validate_projections(events: List[InstitutionalEvent]) -> float:
        """
        Calculates and returns a projection synchronization score (0.0 to 1.0).
        """
        if not events:
            return 1.0
            
        success_count = 0
        for event in events:
            try:
                if not event.identity or not event.projections:
                    raise ProjectionValidationError(f"Missing identity or projections for event {event.id}")
                    
                # Validate Faculty
                identity_faculties = event.identity.faculty_ids
                projection_faculties = {f.faculty_id for f in event.projections.faculty_projections}
                if identity_faculties != projection_faculties:
                    raise ProjectionValidationError(
                        f"Faculty mismatch for event {event.id}: "
                        f"Identity has {identity_faculties}, projections have {projection_faculties}"
                    )

                # Validate Cohorts
                identity_cohorts = event.identity.cohort_ids
                projection_cohorts = {c.cohort_id for c in event.projections.section_projections}
                if identity_cohorts != projection_cohorts:
                    raise ProjectionValidationError(
                        f"Cohort mismatch for event {event.id}: "
                        f"Identity has {identity_cohorts}, projections have {projection_cohorts}"
                    )

                # Validate Room Projection Capacity
                room_proj = event.projections.room_projection
                if not room_proj:
                    raise ProjectionValidationError(f"Missing room projection for event {event.id}")
                    
                total_students = sum(c.student_count for c in event.projections.section_projections)
                if total_students > room_proj.capacity_demanded:
                    raise ProjectionValidationError(
                        f"Capacity violation for event {event.id}: "
                        f"Total students ({total_students}) exceeds room capacity demanded ({room_proj.capacity_demanded})"
                    )

                success_count += 1
            except ProjectionValidationError:
                continue

        return success_count / len(events)

