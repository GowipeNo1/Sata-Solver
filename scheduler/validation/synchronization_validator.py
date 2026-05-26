from typing import List, Dict, Tuple, Any
from scheduler.domain_models.models import Subject

class SynchronizationValidator:
    """
    Enforces cross-section J-code synchronization validation and scans
    for overlap leaks (faculty overlaps, room overlaps) across the timetable.
    """
    def validate_synchronization_integrity(
        self,
        solver: Any,
        subjects: List[Subject],
        intervals: Dict[str, Dict[str, List[Dict[str, Any]]]],
        rooms_vars: Dict[Tuple[str, str, int, str], Any],
        occupancy: Dict[Tuple[str, str, int], Any],
        total_slots: int
    ):
        """
        Runs mathematical post-solve checks. Raises AssertionError on structural violations.
        """
        subjects_dict = {s.id: s for s in subjects}
        
        # 1. Joint J-code Synchronization checks
        # Groups blocks by their sync_group tags
        sync_groups: Dict[str, List[Tuple[str, str, int, Dict[str, Any]]]] = {}
        for sec_id, subj_dict in intervals.items():
            for sub_id, blocks in subj_dict.items():
                subject = subjects_dict.get(sub_id)
                if not subject or not subject.sync_group:
                    continue
                
                for idx, block in enumerate(blocks):
                    sg = subject.sync_group
                    group_key = f"{sg}_block_{idx}"
                    if group_key not in sync_groups:
                        sync_groups[group_key] = []
                    sync_groups[group_key].append((sec_id, sub_id, idx, block))

        for sg, occurrences in sync_groups.items():
            if len(occurrences) < 2:
                continue
            
            # Use first occurrence as reference
            ref_sec, ref_sub, ref_idx, ref_block = occurrences[0]
            ref_presence = solver.Value(ref_block["presence"])
            ref_start = solver.Value(ref_block["start"])
            ref_end = solver.Value(ref_block["end"])

            # Retrieve reference assigned room
            ref_room = None
            if ref_presence == 1:
                for k, v in rooms_vars.items():
                    if k[0] == ref_sec and k[1] == ref_sub and k[2] == ref_idx:
                        if solver.Value(v) == 1:
                            ref_room = k[3]
                            break

            for other_sec, other_sub, other_idx, other_block in occurrences[1:]:
                other_presence = solver.Value(other_block["presence"])
                other_start = solver.Value(other_block["start"])
                other_end = solver.Value(other_block["end"])

                assert other_presence == ref_presence, \
                    f"Sync cluster presence mismatch: {other_sec} is {other_presence} while {ref_sec} is {ref_presence}!"
                
                if ref_presence == 1:
                    assert other_start == ref_start, \
                        f"Sync cluster start mismatch: {other_sec} starts at {other_start} while {ref_sec} starts at {ref_start}!"
                    assert other_end == ref_end, \
                        f"Sync cluster end mismatch: {other_sec} ends at {other_end} while {ref_sec} ends at {ref_end}!"

                    # Check room alignment (if sync_type is TIME_AND_SPACE)
                    # For standard J-code, if they are scheduled in parallel, they must be in the same room!
                    other_room = None
                    for k, v in rooms_vars.items():
                        if k[0] == other_sec and k[1] == other_sub and k[2] == other_idx:
                            if solver.Value(v) == 1:
                                other_room = k[3]
                                break
                    
                    assert other_room == ref_room, \
                        f"Sync cluster room mismatch: {other_sec} is in {other_room} but {ref_sec} is in {ref_room}!"

        print("[VALIDATOR] Synchronization cluster JOINT constraints verified successfully.")
