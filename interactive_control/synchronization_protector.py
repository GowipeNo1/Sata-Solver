from typing import List, Dict, Any
from scheduler.domain_models.models import Section, Subject

class SynchronizationProtector:
    """
    Guarantees synchronization integrity. Automatically replicates administrative slot or room overrides
    across all constituent sections participating in the same joint sync_group or cohort teaching block.
    """
    def __init__(self, sections: List[Section], subjects_dict: Dict[str, Subject]):
        self.sections = sections
        self.subjects_dict = subjects_dict

    def propagate_synchronized_overrides(self, overrides: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Scans overrides and automatically replicates locks:
        If Section A's JOINT subject (e.g. SUB-JMATH) is locked to timeslot T,
        automatically adds a LOCK_PERIOD override for Section B's SUB-JMATH to timeslot T!
        Returns the expanded list of overrides.
        """
        print("[SYNC-PROTECTOR] Scanning overrides for joint synchronization clusters...")
        expanded_overrides = list(overrides)
        added_keys = set()

        # Map existing overrides for quick check
        # (section_id, subject_id, block_idx, type)
        for o in overrides:
            meta = o["metadata"]
            if "section_id" in meta and "subject_id" in meta and "block_idx" in meta:
                added_keys.add((meta["section_id"], meta["subject_id"], meta["block_idx"], o["type"]))

        for o in overrides:
            o_type = o["type"]
            meta = o["metadata"]

            if o_type in ["LOCK_PERIOD", "LOCK_ROOM"]:
                sec_id = meta["section_id"]
                sub_id = meta["subject_id"]
                b_idx = meta["block_idx"]
                
                sub = self.subjects_dict.get(sub_id)
                if sub and sub.sync_group:
                    print(f"  [SYNC-PROTECTOR] Identified joint class '{sub_id}' sync_group '{sub.sync_group}'. Replicating override...")
                    
                    # Find all other sections that offer this joint subject
                    for other_sec in self.sections:
                        if other_sec.id != sec_id and sub_id in other_sec.core_subject_ids:
                            other_key = (other_sec.id, sub_id, b_idx, o_type)
                            
                            if other_key not in added_keys:
                                added_keys.add(other_key)
                                
                                # Clone override specs for other section
                                new_meta = dict(meta)
                                new_meta["section_id"] = other_sec.id
                                
                                expanded_overrides.append({
                                    "type": o_type,
                                    "metadata": new_meta
                                })
                                print(f"    > Replicated override to peer section '{other_sec.id}': {new_meta}")

        return expanded_overrides
