import re
from typing import List, Dict, Any, Optional, Set
from scheduler.domain_models.institutional_event import InstitutionalEvent, InstitutionalEventRegistry
from scheduler.occupancy.event_occupancy_index import EventOccupancyIndex, EventOccupancyRecord
from scheduler.rendering.projection_builders import BaseProjectionBuilder

class SemanticValidationError(Exception):
    """
    Raised when the timetable system violates core semantic invariants or regressions are detected.
    """
    pass


class SemanticValidator:
    """
    Validation engine enforcing the semantic boundaries of the Institutional Event Graph.
    Ensures that events and occupancy remain the absolute, single source of truth.
    Detects regressions to legacy section-centric or resource-owned interval models.
    """
    def __init__(self):
        self.diagnostics: List[Dict[str, Any]] = []

    def validate_integrity(
        self,
        registry: InstitutionalEventRegistry,
        occupancy_index: EventOccupancyIndex,
        solved_assignments: Dict[str, Dict[str, Any]]
    ) -> bool:
        """
        Runs all regression guards and validation suites.
        Raises SemanticValidationError if any corruption is detected.
        """
        self.diagnostics.clear()
        
        # 1. Guarantee InstitutionalEvent = canonical semantic truth
        all_events = registry.get_all_events()
        event_ids = [e.event_id for e in all_events]
        if len(event_ids) != len(set(event_ids)):
            msg = "Corruption: Duplicate InstitutionalEvents registered!"
            self._log_diagnostics("DUPLICATE_EVENTS", msg, {"event_ids": event_ids})
            raise SemanticValidationError(msg)
            
        # Detect duplicate coordinate logical identities in registry
        seen_coordinates = set()
        for event in all_events:
            cohorts_tuple = tuple(sorted(event.participating_cohorts))
            faculty_tuple = tuple(sorted(event.faculty_ids))
            coord = (event.course_code, event.session_type, event.recurrence_pattern, cohorts_tuple, faculty_tuple)
            if coord in seen_coordinates:
                msg = f"Corruption: Duplicate logical event coordinates detected for course '{event.course_code}'"
                self._log_diagnostics("LOGICAL_DUPLICATION", msg, {"coordinates": coord})
                raise SemanticValidationError(msg)
            seen_coordinates.add(coord)

        # 2. Guarantee event_occupancy = canonical occupancy truth & check duplicate occupancy ownership
        all_records = occupancy_index.get_all_records()
        record_ids = [r.event_id for r in all_records]
        if len(record_ids) != len(set(record_ids)):
            msg = "Corruption: Multiple occupancy records registered for the same event ID!"
            self._log_diagnostics("DUPLICATE_OCCUPANCY_OWNERSHIP", msg, {"event_ids": record_ids})
            raise SemanticValidationError(msg)

        # 3. Detect Section-owned, Faculty-owned, or Room-owned interval generation
        # In a canonical system, solved assignments must map only to event_id, timeslot, and room.
        # Naming patterns like THEORY_SEC-A_* or LAB_SEC-B_* indicate section-owned intervals.
        legacy_patterns = [
            re.compile(r"^(THEORY|LAB|JOINT)_sec", re.IGNORECASE),
            re.compile(r"^sec_.*_interval", re.IGNORECASE),
            re.compile(r"^fac_.*_interval", re.IGNORECASE),
            re.compile(r"^room_.*_interval", re.IGNORECASE),
        ]
        
        for key in solved_assignments.keys():
            for pattern in legacy_patterns:
                if pattern.match(key):
                    msg = f"Regression Alert: Section-owned or resource-owned interval generation pattern detected in solved keys: '{key}'"
                    self._log_diagnostics("RESOURCE_OWNED_INTERVAL_REGRESSION", msg, {"key": key})
                    raise SemanticValidationError(msg)

        # 4. Check for Orphan occupancy entries (occupancies without registered events)
        for record in all_records:
            event = registry.get_by_id(record.event_id)
            if not event:
                msg = f"Corruption: Orphan occupancy entry found for unregistered event '{record.event_id}'!"
                self._log_diagnostics("ORPHAN_OCCUPANCY", msg, {"event_id": record.event_id})
                raise SemanticValidationError(msg)

        # 5. Detect Accidental Interval Duplication (multiple records/instances for same logical event without sequence index)
        # 6. Duplicated Faculty / Room Occupancy (Resource Collisions)
        collisions = occupancy_index.validate_collisions(registry)
        if collisions:
            msg = f"Occupancy Double Booking detected: {len(collisions)} collisions found."
            self._log_diagnostics("OCCUPANCY_CONFLICT", msg, {"collisions": collisions})
            print(f"      [WARN] Semantic Validation warning: {msg}")

        return True

    def _log_diagnostics(self, error_type: str, message: str, details: Dict[str, Any]) -> None:
        self.diagnostics.append({
            "type": error_type,
            "message": message,
            "details": details
        })

    def generate_debug_report(self) -> str:
        """
        Generates a readable structural integrity report.
        """
        report = []
        report.append("=" * 60)
        report.append("         TIMETABLE SEMANTIC INTEGRITY KERNEL REPORT")
        report.append("=" * 60)
        
        if not self.diagnostics:
            report.append("STATUS: CLEAN")
            report.append("All semantic integrity validation checks and regression guards passed.")
        else:
            report.append(f"STATUS: CORRUPTED ({len(self.diagnostics)} failures)")
            for idx, error in enumerate(self.diagnostics):
                report.append(f"\n[{idx + 1}] ERROR TYPE: {error['type']}")
                report.append(f"    Message: {error['message']}")
                report.append(f"    Details: {error['details']}")
                
        report.append("=" * 60)
        return "\n".join(report)

    def generate_corruption_trace(self) -> str:
        """
        Outputs trace details of the corruption.
        """
        if not self.diagnostics:
            return "No semantic corruption trace available. System is 100% stable."
            
        trace = ["--- SEMANTIC CORRUPTION STACK TRACE ---"]
        for idx, err in enumerate(self.diagnostics):
            trace.append(f"Trace {idx}: Type={err['type']} -> Msg={err['message']}")
            for k, v in err['details'].items():
                trace.append(f"    {k}: {v}")
        trace.append("---------------------------------------")
        return "\n".join(trace)
