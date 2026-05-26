from ortools.sat.python import cp_model
from typing import Dict, List, Tuple, Any
from scheduler.domain_models.models import Section, Subject

def apply_room_synchronization(
    model: cp_model.CpModel,
    room_allocations: Dict[Tuple[str, str, int, str], cp_model.IntVar],
    sections: List[Section],
    subjects_dict: Dict[str, Subject],
    intervals: Dict[str, Dict[str, List[Dict[str, Any]]]],
    rooms: List[Any]
):
    """
    Hard Constraint:
    Enforces that synchronized joint subjects must occupy the exact same physical room.
    If Section A and Section B take the same J-code subject at block b, and Section A is
    assigned Room R, then Section B must also be assigned Room R.
    """
    # 1. Group J-code block assignments across sections
    sync_blocks: Dict[str, List[Tuple[str, int]]] = {}

    for section in sections:
        for sub_id in section.core_subject_ids:
            subject = subjects_dict[sub_id]
            if subject.sync_group:
                blocks = intervals[section.id][sub_id]
                for block_idx in range(len(blocks)):
                    key = f"{subject.sync_group}_b{block_idx}"
                    if key not in sync_blocks:
                        sync_blocks[key] = []
                    sync_blocks[key].append((section.id, sub_id, block_idx))

    # 2. Enforce room assignment equality across J-code groups
    for key, blocks in sync_blocks.items():
        if len(blocks) < 2:
            continue

        anchor_sec_id, anchor_sub_id, anchor_block_idx = blocks[0]

        for other_sec_id, other_sub_id, other_block_idx in blocks[1:]:
            for room in rooms:
                anchor_key = (anchor_sec_id, anchor_sub_id, anchor_block_idx, room.id)
                other_key = (other_sec_id, other_sub_id, other_block_idx, room.id)

                if anchor_key in room_allocations and other_key in room_allocations:
                    # Enforce identical room assignment
                    model.Add(room_allocations[other_key] == room_allocations[anchor_key])
