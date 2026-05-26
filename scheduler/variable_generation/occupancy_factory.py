from ortools.sat.python import cp_model
from typing import Dict, List, Tuple, Any
from scheduler.domain_models.models import Section, Subject, AcademicCalendar

class OccupancyFactory:
    """
    Creates the Boolean occupancy decision grid for (Section, Subject, Timeslot),
    and implements highly-optimized linear start-channelling constraints.
    """
    def __init__(self, model: cp_model.CpModel, calendar: AcademicCalendar):
        self.model = model
        self.calendar = calendar
        self.total_slots = len(calendar.time_slots)

    def create_occupancy_grid(
        self, 
        sections: List[Section], 
        subjects_dict: Dict[str, Subject]
    ) -> Dict[Tuple[str, str, int], cp_model.IntVar]:
        """
        Creates BoolVar grid mapping (section_id, subject_id, slot_id) -> CP-SAT variable.
        """
        occupancy = {}
        for section in sections:
            for sub_id in section.core_subject_ids:
                for ts_id in range(self.total_slots):
                    name = f"x_{section.id}_{sub_id}_ts{ts_id}"
                    occupancy[(section.id, sub_id, ts_id)] = self.model.NewBoolVar(name)
        return occupancy

    def channel_intervals_to_occupancy(
        self,
        section_id: str,
        subject_id: str,
        intervals_data: List[Dict[str, Any]],
        occupancy_grid: Dict[Tuple[str, str, int], cp_model.IntVar]
    ):
        """
        Channels high-level IntervalVar starts to the low-level BoolVar occupancy grid
        using a high-performance linear channelling strategy:
        x_t = Sum_{block} Sum_{d=0}^{D-1} start_at[block, t - d]
        """
        # Dictionary to store active indicators per timeslot t across all blocks of this subject
        ts_block_active_vars = {t: [] for t in range(self.total_slots)}

        for block_idx, block in enumerate(intervals_data):
            start_var = block["start"]
            duration = block["duration"]
            presence = block["presence"]
            name = f"chan_{section_id}_{subject_id}_b{block_idx}"

            # 1. Create start-indication Boolean variables: start_at[t] is True iff start_var == t
            start_at = []
            for t in range(self.total_slots):
                is_start_t = self.model.NewBoolVar(f"{name}_start_at_ts{t}")
                self.model.Add(start_var == t).OnlyEnforceIf(is_start_t)
                start_at.append(is_start_t)

            # Ensure start indicator sum matches presence state
            self.model.Add(sum(start_at) == presence)

            # 2. Accumulate block active contributions per timeslot t
            for t in range(self.total_slots):
                occupying_terms = []
                for d in range(duration):
                    start_ts_index = t - d
                    if 0 <= start_ts_index < self.total_slots:
                        occupying_terms.append(start_at[start_ts_index])

                block_active_t = self.model.NewBoolVar(f"{name}_active_ts{t}")
                if occupying_terms:
                    self.model.Add(block_active_t == sum(occupying_terms))
                else:
                    self.model.Add(block_active_t == 0)
                
                ts_block_active_vars[t].append(block_active_t)

        # 3. Channel distinct block variables to the shared section-subject occupancy grid
        for t in range(self.total_slots):
            occ_key = (section_id, subject_id, t)
            if occ_key in occupancy_grid:
                x_t = occupancy_grid[occ_key]
                # Enforce x_t is active iff any block of this subject is active at t
                model_vars = ts_block_active_vars[t]
                if model_vars:
                    self.model.Add(x_t == sum(model_vars))
                else:
                    self.model.Add(x_t == 0)
