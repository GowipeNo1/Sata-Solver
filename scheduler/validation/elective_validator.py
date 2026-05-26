from typing import List, Dict, Tuple, Any
from scheduler.domain_models.models import Section, ElectiveGroup

class ElectiveValidator:
    """
    Enforces referential and mathematical integrity of ElectiveGroups:
      - Time Synchronization: All sub-electives reside in the same slots.
      - Room Separation: All parallel electives schedule in distinct classrooms.
    """
    def __init__(self, elective_groups: List[ElectiveGroup]):
        self.elective_groups = elective_groups or []

    def validate_elective_integrity(
        self,
        solver: Any,
        sections: List[Section],
        intervals: Dict[str, Dict[str, List[Dict[str, Any]]]],
        rooms_vars: Dict[Tuple[str, str, int, str], Any],
        occupancy: Dict[Tuple[str, str, int], Any],
        total_slots: int
    ):
        """
        Runs mathematical post-solve checks. Raises AssertionError on structural violations.
        """
        for eg in self.elective_groups:
            for section in sections:
                # Check if section offers this elective group
                has_group = any(
                    sub_id in section.core_subject_ids or sub_id in getattr(section, "elective_subject_ids", [])
                    for sub_id in eg.subject_ids
                )
                if not has_group:
                    continue

                anchor_intervals = intervals[section.id].get(eg.id)
                assert anchor_intervals is not None, f"Anchor intervals for elective group {eg.id} are missing!"

                # Gather active timeslots for the anchor group
                anchor_active_slots = []
                for t in range(total_slots):
                    occ_key = (section.id, eg.id, t)
                    if occ_key in occupancy:
                        if solver.Value(occupancy[occ_key]) == 1:
                            anchor_active_slots.append(t)

                assert len(anchor_active_slots) == eg.weekly_hours, \
                    f"Elective Group {eg.id} has {len(anchor_active_slots)} hours scheduled, expected {eg.weekly_hours}!"

                # 1. TIME Synchronization Assertion
                for sub_id in eg.subject_ids:
                    sub_active_slots = []
                    for t in range(total_slots):
                        occ_key = (section.id, sub_id, t)
                        if occ_key in occupancy:
                            if solver.Value(occupancy[occ_key]) == 1:
                                sub_active_slots.append(t)
                    
                    assert sub_active_slots == anchor_active_slots, \
                        f"Time synchronization broke: Subject '{sub_id}' timeslots {sub_active_slots} mismatch anchor {anchor_active_slots}!"

                # 2. ROOM Distinctness Assertion (Space separation)
                for block_idx in range(len(anchor_intervals)):
                    presence_var = anchor_intervals[block_idx]["presence"]
                    if solver.Value(presence_var) == 1:
                        assigned_rooms = {}
                        for sub_id in eg.subject_ids:
                            sub_blocks = intervals[section.id][sub_id]
                            # Find room assigned to this sub-subject at this block index
                            room_assigned = None
                            for k, v in rooms_vars.items():
                                if k[0] == section.id and k[1] == sub_id and k[2] == block_idx:
                                    if solver.Value(v) == 1:
                                        room_assigned = k[3]
                                        break
                            assert room_assigned is not None, f"Elective subject '{sub_id}' at block {block_idx} has no room assigned!"
                            assigned_rooms[sub_id] = room_assigned

                        # Assert distinctness of rooms
                        rooms_list = list(assigned_rooms.values())
                        assert len(set(rooms_list)) == len(rooms_list), \
                            f"Room Collision: Electives shared the same room! {assigned_rooms}"
        
        print("[VALIDATOR] ElectiveGroup synchronized time and space distinctness verified successfully.")
