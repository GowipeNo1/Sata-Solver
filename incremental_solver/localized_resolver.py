from ortools.sat.python import cp_model
from typing import Dict, List, Tuple, Any

class LocalizedResolver:
    """
    Manages variables locking during localized reoptimization.
    Freezes the start timeslots and room assignments of all unaffected blocks,
    while leaving affected blocks unlocked to reschedule.
    """
    def __init__(self, model: cp_model.CpModel, registry: Dict[str, Any]):
        self.model = model
        self.registry = registry
        self.intervals = registry["intervals"]
        self.rooms_vars = registry["rooms"]

    def apply_freeze_boundaries(
        self,
        previous_solution: Dict[str, Any],
        unlocked_blocks: List[Tuple[str, str, int]]
    ) -> int:
        """
        Freezes the start timeslots and room assignments of all blocks NOT in the unlocked list:
        - block["start"] == prev_start
        - room_var[(sec, sub, b_idx, prev_room)] == 1
        Returns the number of variables frozen.
        """
        frozen_count = 0
        unlocked_set = set(unlocked_blocks)

        for sec_id, sub_dict in previous_solution.items():
            for sub_id, blocks_list in sub_dict.items():
                for block_idx, block_data in enumerate(blocks_list):
                    # Check if this block is affected/unlocked
                    key = (sec_id, sub_id, block_idx)
                    if key in unlocked_set:
                        continue # Leave unlocked to reoptimize!

                    # Freeze start timeslot and presence
                    if sec_id in self.intervals and sub_id in self.intervals[sec_id]:
                        curr_blocks = self.intervals[sec_id][sub_id]
                        if block_idx < len(curr_blocks):
                            block_var = curr_blocks[block_idx]
                            
                            self.model.Add(block_var["start"] == block_data["start_slot"])
                            self.model.Add(block_var["presence"] == block_data["presence"])
                            frozen_count += 2

                            # Freeze room assignments
                            prev_room = block_data["room_id"]
                            if prev_room != "FREE":
                                room_key = (sec_id, sub_id, block_idx, prev_room)
                                if room_key in self.rooms_vars:
                                    self.model.Add(self.rooms_vars[room_key] == 1)
                                    frozen_count += 1
                                    
        print(f"[LOCALIZED-RESOLVER] Froze {frozen_count} scheduling bounds for unaffected regions.")
        return frozen_count
