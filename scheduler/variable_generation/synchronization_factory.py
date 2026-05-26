from ortools.sat.python import cp_model
from typing import Dict, List, Any

class SynchronizationFactory:
    """
    Synchronizes JOINT subject session intervals across different sections,
    binding starts, ends, and presence variables.
    """
    def __init__(self, model: cp_model.CpModel):
        self.model = model

    def synchronize_joint_groups(
        self, 
        section_intervals: Dict[str, Dict[str, List[Dict[str, Any]]]]
    ):
        """
        Groups intervals of JOINT subjects by their sync_group tag,
        and enforces equality constraints on starts, ends, and presence.
        
        `section_intervals` structure:
          section_id -> subject_id -> list of block_data dictionaries
        """
        # 1. Group blocks by synchronization tag
        sync_groups: Dict[str, List[Dict[str, Any]]] = {}

        for sec_id, subjects_data in section_intervals.items():
            for sub_id, blocks in subjects_data.items():
                for block_idx, block in enumerate(blocks):
                    # We look at block metadata (which the manager will inject)
                    sync_tag = block.get("sync_group")
                    if not sync_tag:
                        continue

                    # Group matching lecture offsets
                    group_key = f"{sync_tag}_block_{block_idx}"
                    if group_key not in sync_groups:
                        sync_groups[group_key] = []
                    sync_groups[group_key].append(block)

        # 2. Enforce absolute synchronization
        for group_key, group_blocks in sync_groups.items():
            if len(group_blocks) < 2:
                continue

            # Anchor block is the first block in the group
            anchor = group_blocks[0]
            anchor_start = anchor["start"]
            anchor_end = anchor["end"]
            anchor_presence = anchor["presence"]

            for other in group_blocks[1:]:
                # Force starts, ends, and presence variables to be identical
                self.model.Add(other["start"] == anchor_start)
                self.model.Add(other["end"] == anchor_end)
                self.model.Add(other["presence"] == anchor_presence)
