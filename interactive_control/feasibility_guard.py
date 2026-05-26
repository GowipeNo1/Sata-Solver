from typing import List, Dict, Any, Tuple
from scheduler.domain_models.models import Subject

class FeasibilityGuard:
    """
    Executes high-speed pre-solve structural checks to flag immediate logical override conflicts
    (such as parallel faculty overlaps or room capacity violations) before running CP-SAT.
    """
    def __init__(self, subjects_dict: Dict[str, Subject]):
        self.subjects_dict = subjects_dict

    def pre_check_overrides(self, overrides: List[Dict[str, Any]]) -> Tuple[bool, List[str]]:
        """
        Scans overrides list for structural conflicts:
        1. Faculty Collision: Same faculty member assigned to different overrides at the same timeslot.
        2. Room Overlap: Same room assigned to different non-joint overrides at the same timeslot.
        Returns a tuple of (is_feasible, list_of_error_warnings).
        """
        warnings = []
        is_feasible = True

        # Track locked slot assignments
        # (faculty_id, start_slot) -> list of section-subjects
        fac_locks: Dict[Tuple[str, int], List[str]] = {}
        # (room_id, start_slot) -> list of section-subjects
        room_locks: Dict[Tuple[str, int], List[str]] = {}

        # First, extract LOCK_PERIOD overrides
        period_locks = [o for o in overrides if o["type"] == "LOCK_PERIOD"]
        room_override_locks = [o for o in overrides if o["type"] == "LOCK_ROOM"]

        # Map lock periods for quick lookup
        locks_map = {} # (section_id, subject_id, block_idx) -> start_slot
        for o in period_locks:
            meta = o["metadata"]
            key = (meta["section_id"], meta["subject_id"], meta["block_idx"])
            locks_map[key] = meta["start_slot"]

        # 1. Analyze Faculty Overlaps in Overrides
        for key, start_slot in locks_map.items():
            sec_id, sub_id, b_idx = key
            sub = self.subjects_dict.get(sub_id)
            if sub and sub.faculty_ids:
                fac_id = sub.faculty_ids[0]
                fac_key = (fac_id, start_slot)
                if fac_key not in fac_locks:
                    fac_locks[fac_key] = []
                fac_locks[fac_key].append(f"{sec_id}:{sub_id}")

        for fac_key, occurrences in fac_locks.items():
            if len(occurrences) > 1:
                is_feasible = False
                warn_msg = f"FACULTY OVERLAP: Faculty '{fac_key[0]}' is locked parallelly to classes {occurrences} at timeslot {fac_key[1]}!"
                warnings.append(warn_msg)
                print(f"[FEASIBILITY-GUARD] [WARNING] {warn_msg}")

        # 2. Analyze Room Collisions in Overrides
        # Match LOCK_ROOM with their timeslots
        for o in room_override_locks:
            meta = o["metadata"]
            sec_id = meta["section_id"]
            sub_id = meta["subject_id"]
            b_idx = meta["block_idx"]
            room_id = meta["room_id"]

            time_key = (sec_id, sub_id, b_idx)
            if time_key in locks_map:
                start_slot = locks_map[time_key]
                room_key = (room_id, start_slot)
                
                # Exclude synchronized/joint subjects taught by the same teacher or sync group from collision checks
                sub = self.subjects_dict.get(sub_id)
                if sub and not sub.sync_group:
                    if room_key not in room_locks:
                        room_locks[room_key] = []
                    room_locks[room_key].append(f"{sec_id}:{sub_id}")

        for room_key, occurrences in room_locks.items():
            if len(occurrences) > 1:
                is_feasible = False
                warn_msg = f"ROOM COLLISION: Room '{room_key[0]}' is locked parallelly to separate classes {occurrences} at timeslot {room_key[1]}!"
                warnings.append(warn_msg)
                print(f"[FEASIBILITY-GUARD] [WARNING] {warn_msg}")

        return is_feasible, warnings
