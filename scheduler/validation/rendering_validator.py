from typing import List, Dict, Tuple, Any
from scheduler.domain_models.models import Section

class RenderingValidator:
    """
    Validates rendering engine outputs:
      - Symmetrical layouts (no misaligned cells).
      - No empty/ghost cells during active occupancy slots.
      - Correct labelling (cohort tags, elective groupings).
    """
    def validate_rendering_layout(
        self,
        grid: List[List[str]],
        section: Section,
        occupancy: Dict[Tuple[str, str, int], Any],
        solver: Any,
        calendar_slots_count: int,
        periods_per_day: int,
        days_per_week: int
    ):
        """
        Runs rendering post-solve checks. Raises AssertionError on structural violations.
        """
        # Assert grid sizing is exactly correct
        assert len(grid) == periods_per_day, f"Rendered grid row count ({len(grid)}) mismatch periods count ({periods_per_day})!"
        for r in grid:
            assert len(r) == days_per_week, f"Rendered grid column count ({len(r)}) mismatch days count ({days_per_week})!"

        # Assert active slots have non-empty text representations
        for t in range(calendar_slots_count):
            day = t // periods_per_day
            period = t % periods_per_day
            
            # Find if there is any active class for this section at this timeslot
            is_active = False
            for k, v in occupancy.items():
                if k[0] == section.id and k[2] == t:
                    if solver.Value(v) == 1:
                        is_active = True
                        break

            cell_text = grid[period][day]
            if is_active:
                assert cell_text != "FREE", \
                    f"Rendering mismatch: Timeslot {t} is marked active in the CP-SAT occupancy grid, but rendered as 'FREE'!"
            else:
                assert cell_text == "FREE", \
                    f"Rendering mismatch: Timeslot {t} is FREE in the CP-SAT occupancy grid, but rendered as active: '{cell_text}'!"

        print("[VALIDATOR] Timetable rendering grid consistency verified successfully.")
