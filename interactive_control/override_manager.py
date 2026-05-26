from typing import List, Dict, Any

class OverrideManager:
    """
    Standardizes the administrative override collection.
    Supports overrides such as LOCK_PERIOD, LOCK_ROOM, FREEZE_FACULTY, and FREE_PERIOD,
    enforcing schemas before submitting to the lock engine.
    """
    def __init__(self):
        self.overrides: List[Dict[str, Any]] = []

    def add_override(self, override_type: str, metadata: Dict[str, Any]) -> None:
        """
        Submits an administrative intervention to the manager.
        Supported types:
        - 'LOCK_PERIOD': keys {'section_id', 'subject_id', 'block_idx', 'start_slot'}
        - 'LOCK_ROOM': keys {'section_id', 'subject_id', 'block_idx', 'room_id'}
        - 'FREE_PERIOD': keys {'section_id', 'slot_id'}
        - 'FREEZE_FACULTY': keys {'section_id', 'subject_id', 'block_idx', 'faculty_id'}
        """
        # Validate metadata keys
        required_keys = {
            "LOCK_PERIOD": {"section_id", "subject_id", "block_idx", "start_slot"},
            "LOCK_ROOM": {"section_id", "subject_id", "block_idx", "room_id"},
            "FREE_PERIOD": {"section_id", "slot_id"},
            "FREEZE_FACULTY": {"section_id", "subject_id", "block_idx", "faculty_id"}
        }

        if override_type in required_keys:
            missing = required_keys[override_type] - set(metadata.keys())
            if missing:
                raise ValueError(f"Missing keys {missing} for override type {override_type}.")
        
        self.overrides.append({
            "type": override_type,
            "metadata": metadata
        })
        print(f"[OVERRIDE-MANAGER] Validated and logged override '{override_type}': {metadata}")

    def get_all_overrides(self) -> List[Dict[str, Any]]:
        return self.overrides

    def clear(self) -> None:
        self.overrides.clear()
