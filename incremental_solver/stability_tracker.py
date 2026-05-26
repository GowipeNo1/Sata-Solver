from typing import Dict, Any, List

class StabilityTracker:
    """
    Tracks and compiles reoptimization stability metrics to assess continuity.
    Calculates Reschedule Density, Disruption Score, and Stability Retention.
    """
    def __init__(self):
        pass

    def evaluate_stability(
        self,
        previous_solution: Dict[str, Any],
        new_solution: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Compares two solution grids and returns metrics:
        - changed_intervals: count of blocks whose timeslots or rooms shifted.
        - total_blocks: total count of scheduled blocks.
        - reschedule_density: % of blocks shifted.
        - stability_retention: % of blocks that remained exactly identical.
        """
        total_blocks = 0
        changed_intervals = 0

        for sec_id, sub_dict in previous_solution.items():
            for sub_id, blocks_list in sub_dict.items():
                for b_idx, prev_b in enumerate(blocks_list):
                    total_blocks += 1
                    
                    # Look up new block data
                    has_changed = False
                    if sec_id in new_solution and sub_id in new_solution[sec_id]:
                        new_blocks = new_solution[sec_id][sub_id]
                        if b_idx < len(new_blocks):
                            new_b = new_blocks[b_idx]
                            
                            # Shift if different start timeslot, presence, or room
                            if prev_b["start_slot"] != new_b["start_slot"]:
                                has_changed = True
                            elif prev_b["room_id"] != new_b["room_id"]:
                                has_changed = True
                            elif prev_b["presence"] != new_b["presence"]:
                                has_changed = True
                                
                    if has_changed:
                        changed_intervals += 1

        stability_retention = 1.0 - (changed_intervals / total_blocks) if total_blocks > 0 else 1.0
        reschedule_density = changed_intervals / total_blocks if total_blocks > 0 else 0.0

        return {
            "total_blocks": total_blocks,
            "changed_intervals": changed_intervals,
            "reschedule_density_pct": reschedule_density * 100.0,
            "stability_retention_pct": stability_retention * 100.0
        }
