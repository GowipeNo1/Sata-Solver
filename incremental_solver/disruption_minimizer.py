from ortools.sat.python import cp_model
from typing import Dict, List, Tuple, Any

class DisruptionMinimizer:
    """
    Formulates a Disruption Penalty objective function for CP-SAT reoptimization.
    Penalizes slot displacement and room changes for all unlocked scheduling blocks
    to guarantee maximum layout continuity and stability.
    """
    def __init__(self, model: cp_model.CpModel, registry: Dict[str, Any]):
        self.model = model
        self.registry = registry
        self.intervals = registry["intervals"]
        self.rooms_vars = registry["rooms"]

    def formulate_disruption_objective(
        self,
        previous_solution: Dict[str, Any],
        unlocked_blocks: List[Tuple[str, str, int]],
        weight_time: int = 10,
        weight_room: int = 50
    ) -> Any:
        """
        Builds the minimal disruption objective expression:
        - For each unlocked block, defines abs(start - prev_start) timeslot penalty.
        - Defines (1 - prev_room_assigned) room change penalty.
        Returns the coverage minimization objective expression.
        """
        print(f"[DISRUPTION-MINIMIZER] Formulating disruption penalties for {len(unlocked_blocks)} unlocked blocks...")
        penalty_terms = []

        for key in unlocked_blocks:
            sec_id, sub_id, b_idx = key
            
            if sec_id in previous_solution and sub_id in previous_solution[sec_id]:
                prev_data = previous_solution[sec_id][sub_id][b_idx]
                prev_start = prev_data["start_slot"]
                prev_room = prev_data["room_id"]

                if sec_id in self.intervals and sub_id in self.intervals[sec_id]:
                    curr_block = self.intervals[sec_id][sub_id][b_idx]
                    start_var = curr_block["start"]

                    # 1. Timeslot Disruption: abs(start_var - prev_start)
                    # Create difference variable
                    diff_var = self.model.NewIntVar(-100, 100, f"diff_{sec_id}_{sub_id}_b{b_idx}")
                    self.model.Add(diff_var == start_var - prev_start)
                    
                    # Create absolute variable
                    abs_diff = self.model.NewIntVar(0, 100, f"abs_diff_{sec_id}_{sub_id}_b{b_idx}")
                    self.model.AddAbsEquality(abs_diff, diff_var)
                    
                    penalty_terms.append(abs_diff * weight_time)

                    # 2. Room Disruption: (1 - prev_room_var)
                    if prev_room != "FREE":
                        room_key = (sec_id, sub_id, b_idx, prev_room)
                        if room_key in self.rooms_vars:
                            room_var = self.rooms_vars[room_key]
                            
                            # Create room penalty variable
                            room_penalty = self.model.NewIntVar(0, 1, f"room_penalty_{sec_id}_{sub_id}_b{b_idx}")
                            self.model.Add(room_penalty == 1 - room_var)
                            
                            penalty_terms.append(room_penalty * weight_room)

        disruption_penalty = sum(penalty_terms)
        self.model.Minimize(disruption_penalty)
        print(f"  [DISRUPTION-MINIMIZER] Stability-preserving objective successfully set with {len(penalty_terms)} penalty terms.")
        return disruption_penalty
