from typing import Dict, Any, List

class SynchronizationStatusPanel:
    """
    Audits joint-group synchronization and cohort boundary alignments in active solutions,
    flagging timeslot mismatches or capacity drifts.
    """
    def __init__(self):
        pass

    def audit_synchronization_integrity(
        self,
        solution_grid: Dict[str, Any],
        subjects_dict: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Scans all scheduled blocks. If a subject belongs to a joint sync group,
        verifies that it starts at the exact same timeslot across all participating sections.
        """
        total_checks = 0
        failed_checks = 0
        drift_warnings = []

        # Gather scheduled timeslots per joint group
        # (sync_group) -> dict of (section_id -> start_slot)
        sync_map: Dict[str, Dict[str, int]] = {}

        for sec_id, sub_dict in solution_grid.items():
            for sub_id, blocks in sub_dict.items():
                sub = subjects_dict.get(sub_id)
                if sub and sub.sync_group:
                    sync_group = sub.sync_group
                    for block in blocks:
                        if block.get("presence") == 1:
                            start_slot = block["start_slot"]
                            if sync_group not in sync_map:
                                sync_map[sync_group] = {}
                            sync_map[sync_group][sec_id] = start_slot

        for sync_group, sec_map in sync_map.items():
            if len(sec_map) > 1:
                slots_scheduled = list(sec_map.values())
                total_checks += len(slots_scheduled) - 1
                
                # Check if all slots are identical
                first_slot = slots_scheduled[0]
                has_drift = any(s != first_slot for s in slots_scheduled)

                if has_drift:
                    failed_checks += 1
                    warn_msg = f"SYNC DRIFT: Joint group '{sync_group}' has slot mismatch: {sec_map}!"
                    drift_warnings.append(warn_msg)
                    print(f"[SYNC-PANEL] [WARNING] {warn_msg}")

        integrity = (total_checks - failed_checks) / total_checks if total_checks > 0 else 1.0
        return {
            "sync_integrity_ratio": integrity,
            "total_sync_checks": total_checks,
            "failed_sync_checks": failed_checks,
            "drift_warnings": drift_warnings
        }
