from ortools.sat.python import cp_model
from typing import Dict, List, Tuple, Any

class LockEngine:
    """
    Translates validated administrative semantic overrides into hard CP-SAT
    mathematical decision bounds on model variables.
    """
    def __init__(self, model: cp_model.CpModel, registry: Dict[str, Any]):
        self.model = model
        self.registry = registry
        self.intervals = registry["intervals"]
        self.rooms_vars = registry["rooms"]
        self.occupancy = registry["occupancy"]

    def apply_overrides_to_model(self, overrides: List[Dict[str, Any]]) -> int:
        """
        Translates semantic overrides and applies them as hard solver bounds:
        1. LOCK_PERIOD: forces block["start"] == start_slot and block["presence"] == 1.
        2. LOCK_ROOM: forces rooms_vars[(sec, sub, b_idx, room_id)] == 1.
        3. FREE_PERIOD: forces sum(occupancy[(sec, sub, slot_id)]) == 0 for all subjects.
        Returns the number of generated bounds.
        """
        bounds_applied = 0

        for override in overrides:
            o_type = override["type"]
            meta = override["metadata"]

            if o_type == "LOCK_PERIOD":
                sec_id = meta["section_id"]
                sub_id = meta["subject_id"]
                b_idx = meta["block_idx"]
                start_slot = meta["start_slot"]

                if sec_id in self.intervals and sub_id in self.intervals[sec_id]:
                    blocks = self.intervals[sec_id][sub_id]
                    if b_idx < len(blocks):
                        block = blocks[b_idx]
                        # Enforce locked slot and locked presence
                        self.model.Add(block["start"] == start_slot)
                        self.model.Add(block["presence"] == 1)
                        bounds_applied += 2
                        print(f"  [LOCK-ENGINE] Enforced LOCK_PERIOD: Section '{sec_id}', Sub '{sub_id}' block {b_idx} locked to slot {start_slot}.")

            elif o_type == "LOCK_ROOM":
                sec_id = meta["section_id"]
                sub_id = meta["subject_id"]
                b_idx = meta["block_idx"]
                room_id = meta["room_id"]

                # Force room boolean variable to be 1
                key = (sec_id, sub_id, b_idx, room_id)
                if key in self.rooms_vars:
                    self.model.Add(self.rooms_vars[key] == 1)
                    bounds_applied += 1
                    print(f"  [LOCK-ENGINE] Enforced LOCK_ROOM: Section '{sec_id}', Sub '{sub_id}' block {b_idx} locked to room '{room_id}'.")

            elif o_type == "FREE_PERIOD":
                sec_id = meta["section_id"]
                slot_id = meta["slot_id"]

                # Force occupancy of all subjects for section at slot_id to be 0
                for sub_id in self.intervals.get(sec_id, {}).keys():
                    occ_key = (sec_id, sub_id, slot_id)
                    if occ_key in self.occupancy:
                        self.model.Add(self.occupancy[occ_key] == 0)
                        bounds_applied += 1
                print(f"  [LOCK-ENGINE] Enforced FREE_PERIOD: Section '{sec_id}' forced free at timeslot {slot_id}.")

        return bounds_applied
