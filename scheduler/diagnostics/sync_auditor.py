import json
from typing import Dict, List, Tuple, Any

class DesynchronizationError(ValueError):
    """Raised when synchronization checks fail during post-solve audits."""
    pass

class SynchronizationAuditor:
    """
    Rigorously validates synchronization correctness across J-code sessions,
    analyzing start times, end times, and room allocations.
    """
    def __init__(
        self,
        solver: Any,
        sections: List[Any],
        subjects_dict: Dict[str, Any],
        rooms: List[Any],
        intervals: Dict[str, Dict[str, List[Dict[str, Any]]]],
        room_allocations: Dict[Tuple[str, str, int, str], Any]
    ):
        self.solver = solver
        self.sections = sections
        self.subjects_dict = subjects_dict
        self.rooms = rooms
        self.intervals = intervals
        self.room_allocations = room_allocations

    def audit(self) -> Dict[str, Any]:
        """
        Executes a synchronization audit.
        Returns a dictionary summary of matching elements,
        or raises DesynchronizationError if any discrepancy is found.
        """
        print("[AUDIT] Starting Synchronization Stress Validation check...")
        
        # 1. Group J-code blocks across sections
        sync_blocks: Dict[str, List[Dict[str, Any]]] = {}

        for section in self.sections:
            for sub_id in section.core_subject_ids:
                subject = self.subjects_dict[sub_id]
                if subject.sync_group:
                    blocks = self.intervals[section.id][sub_id]
                    for block_idx, block in enumerate(blocks):
                        key = f"{subject.sync_group}_b{block_idx}"
                        if key not in sync_blocks:
                            sync_blocks[key] = []
                            
                        # Build resolved values for this block
                        presence_val = self.solver.Value(block["presence"])
                        start_val = self.solver.Value(block["start"]) if presence_val == 1 else -1
                        end_val = self.solver.Value(block["end"]) if presence_val == 1 else -1
                        
                        # Find assigned room
                        assigned_room = "NONE"
                        if presence_val == 1:
                            for room in self.rooms:
                                alloc_key = (section.id, sub_id, block_idx, room.id)
                                if alloc_key in self.room_allocations:
                                    if self.solver.Value(self.room_allocations[alloc_key]) == 1:
                                        assigned_room = room.id
                                        break
                                        
                        sync_blocks[key].append({
                            "section_id": section.id,
                            "subject_id": sub_id,
                            "block_idx": block_idx,
                            "presence": presence_val,
                            "start": start_val,
                            "end": end_val,
                            "room_id": assigned_room
                        })

        # 2. Assert exact alignment within each group
        audit_summary = {}
        for group_key, group_records in sync_blocks.items():
            if len(group_records) < 2:
                continue

            anchor = group_records[0]
            
            for other in group_records[1:]:
                # Check starts
                if anchor["start"] != other["start"]:
                    self._raise_error(group_key, "start_time", anchor, other)
                # Check ends
                if anchor["end"] != other["end"]:
                    self._raise_error(group_key, "end_time", anchor, other)
                # Check presence
                if anchor["presence"] != other["presence"]:
                    self._raise_error(group_key, "presence", anchor, other)
                # Check room selection
                if anchor["room_id"] != other["room_id"]:
                    self._raise_error(group_key, "room_assignment", anchor, other)
            
            audit_summary[group_key] = {
                "synchronized_sections": [r["section_id"] for r in group_records],
                "presence": anchor["presence"],
                "start": anchor["start"],
                "end": anchor["end"],
                "room_id": anchor["room_id"],
                "status": "LOCKED"
            }

        print("[AUDIT] [PASS] Synchronization holds perfectly across all J-code groups!")
        return audit_summary

    def _raise_error(self, group_key: str, failed_property: str, anchor: Dict[str, Any], other: Dict[str, Any]):
        payload = {
            "sync_group": group_key,
            "failed_property": failed_property,
            "anchor_record": anchor,
            "desynced_record": other,
            "status": "DESYNCHRONIZED"
        }
        raise DesynchronizationError(
            f"Desynchronization detected on J-code group '{group_key}'! "
            f"Property '{failed_property}' mismatch between Section '{anchor['section_id']}' and Section '{other['section_id']}'. "
            f"Details: {json.dumps(payload, indent=2)}"
        )
