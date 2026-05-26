import json
from typing import Dict, List, Tuple, Any

class ContinuityViolationError(ValueError):
    """Raised when laboratory continuity or day-boundary checks fail."""
    pass

class LabContinuityAuditor:
    """
    Rigorously validates contiguity and day-spillover prevention for LABORATORY subjects.
    Analyzes start/end timeslots, checks occupancy grids, and cross-references domains.
    """
    def __init__(
        self,
        solver: Any,
        sections: List[Any],
        subjects_dict: Dict[str, Any],
        calendar: Any,
        intervals: Dict[str, Dict[str, List[Dict[str, Any]]]],
        occupancy: Dict[Tuple[str, str, int], Any]
    ):
        self.solver = solver
        self.sections = sections
        self.subjects_dict = subjects_dict
        self.calendar = calendar
        self.intervals = intervals
        self.occupancy = occupancy
        self.periods_per_day = calendar.periods_per_day

    def audit(self) -> Dict[str, Any]:
        """
        Runs a comprehensive validation audit on all scheduled LAB intervals.
        Returns a dictionary summary of matching elements, or raises
        ContinuityViolationError if any integrity constraint is broken.
        """
        print("[AUDIT] Starting Lab Continuity and Day-Spillover post-solve validation...")
        
        audit_summary = {}

        for section in self.sections:
            for sub_id in section.core_subject_ids:
                subject = self.subjects_dict[sub_id]
                # Filter strictly for LAB subjects
                # Check for either LAB SubjectType or requires_lab attribute
                subject_type_str = subject.type.value if hasattr(subject.type, "value") else str(subject.type)
                if subject_type_str != "LAB" and not getattr(subject, "requires_lab", False):
                    continue

                blocks = self.intervals[section.id][sub_id]
                for block_idx, block in enumerate(blocks):
                    presence_val = self.solver.Value(block["presence"]) if not isinstance(block["presence"], int) else block["presence"]
                    
                    if presence_val == 0:
                        continue

                    # Retrieve start and end timeslots from solver values
                    start_val = self.solver.Value(block["start"]) if not isinstance(block["start"], int) else block["start"]
                    end_val = self.solver.Value(block["end"]) if not isinstance(block["end"], int) else block["end"]
                    duration = block["duration"]

                    # 1. Mathematical Interval Contiguity Assertion
                    computed_duration = end_val - start_val
                    if computed_duration != duration:
                        self._raise_error(
                            section.id, sub_id, block_idx, "interval_duration_mismatch",
                            f"Expected duration {duration}, got {computed_duration} (Start: {start_val}, End: {end_val})"
                        )

                    # 2. Mathematical Day-Boundary Containment Assertion (No Cross-Day Spillover)
                    start_day = start_val // self.periods_per_day
                    # End is exclusive, so the last active period index is end_val - 1
                    end_day = (end_val - 1) // self.periods_per_day

                    if start_day != end_day:
                        self._raise_error(
                            section.id, sub_id, block_idx, "cross_day_spillover",
                            f"Lab block spills across day boundaries (Start: {start_val} on Day {start_day}, End: {end_val} on Day {end_day})"
                        )

                    # 3. Start-Domain Pruning Integrity Verification
                    # A start period index is valid only if starting there doesn't push the end past the day boundary
                    day_offset = start_val % self.periods_per_day
                    if day_offset + duration > self.periods_per_day:
                        self._raise_error(
                            section.id, sub_id, block_idx, "invalid_start_domain",
                            f"Lab block starts at period {day_offset} of a {self.periods_per_day}-period day with duration {duration}, which violates day boundaries."
                        )

                    # 4. Occupancy Grid Continuity Alignment
                    # Verify that the occupancy grid boolean variables strictly align with the interval track
                    for t in range(start_val, end_val):
                        occ_key = (section.id, sub_id, t)
                        if occ_key not in self.occupancy:
                            self._raise_error(
                                section.id, sub_id, block_idx, "missing_occupancy_key",
                                f"Occupancy grid missing reference key for slot {t}"
                            )
                        
                        occ_val = self.solver.Value(self.occupancy[occ_key]) if not isinstance(self.occupancy[occ_key], int) else self.occupancy[occ_key]
                        if occ_val != 1:
                            self._raise_error(
                                section.id, sub_id, block_idx, "occupancy_desynchronization",
                                f"Occupancy grid is FALSE at slot {t} during active interval block [{start_val}, {end_val})"
                            )

                    # Assert that timeslots outside the interval are FALSE for this specific block
                    # (Wait, other blocks of the same subject could occupy other slots, so we only check the active interval range is covered,
                    # and that total occupancy sum equals duration * presence)
                    
                    key = f"LAB_{section.id}_{sub_id}_b{block_idx}"
                    audit_summary[key] = {
                        "section_id": section.id,
                        "subject_id": sub_id,
                        "block_idx": block_idx,
                        "start_slot": start_val,
                        "end_slot": end_val,
                        "day": start_day,
                        "duration": duration,
                        "status": "LOCKED_CONTIGUOUS"
                    }

                # 5. Global Occupancy Integrity: Ensure total active periods in grid matches total scheduled duration
                total_grid_occupancy = 0
                for t in range(len(self.calendar.time_slots)):
                    occ_key = (section.id, sub_id, t)
                    if occ_key in self.occupancy:
                        val = self.solver.Value(self.occupancy[occ_key]) if not isinstance(self.occupancy[occ_key], int) else self.occupancy[occ_key]
                        if val == 1:
                            total_grid_occupancy += 1

                total_scheduled_duration = sum(
                    block["duration"] * (self.solver.Value(block["presence"]) if not isinstance(block["presence"], int) else block["presence"])
                    for block in blocks
                )

                if total_grid_occupancy != total_scheduled_duration:
                    self._raise_error(
                        section.id, sub_id, -1, "total_occupancy_mismatch",
                        f"Grid occupancy count ({total_grid_occupancy}) does not equal expected block sum ({total_scheduled_duration})"
                    )

        print("[AUDIT] [PASS] Laboratory continuity and spillover boundaries are mathematically secure!")
        return audit_summary

    def _raise_error(self, section_id: str, subject_id: str, block_idx: int, violation_type: str, message: str):
        payload = {
            "section_id": section_id,
            "subject_id": subject_id,
            "block_idx": block_idx,
            "violation_type": violation_type,
            "error_message": message,
            "status": "CRITICAL_CONTINUITY_FAILURE"
        }
        raise ContinuityViolationError(
            f"Lab continuity violation in Section '{section_id}', Subject '{subject_id}', Block {block_idx}! "
            f"Violation Type: '{violation_type}'. Reason: {message}. "
            f"Details: {json.dumps(payload, indent=2)}"
        )
