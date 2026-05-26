import json
import os
from typing import Dict, Any, Optional

class RollbackManager:
    """
    Manages deterministic state checkpoints for the scheduling system.
    Saves and loads serialization-safe snapshots of solved timetables and configuration states,
    allowing the system to rollback instantly to the last known stable state in case of solver collapse.
    """
    def __init__(self, storage_dir: str = "resilience_checkpoints"):
        self.storage_dir = os.path.abspath(storage_dir)
        os.makedirs(self.storage_dir, exist_ok=True)

    def create_checkpoint(self, checkpoint_id: str, data: Dict[str, Any]) -> str:
        """
        Serializes and saves the active timetable solution or model state.
        Returns the absolute filepath of the saved checkpoint.
        """
        filepath = os.path.join(self.storage_dir, f"checkpoint_{checkpoint_id}.json")
        payload = {
            "checkpoint_id": checkpoint_id,
            "timestamp": os.path.getmtime(self.storage_dir),  # fallback to current clock in helper
            "data": data
        }
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(payload, f, indent=4)
        print(f"[ROLLBACK] Checkpoint '{checkpoint_id}' successfully saved to {filepath}")
        return filepath

    def load_checkpoint(self, checkpoint_id: str) -> Optional[Dict[str, Any]]:
        """
        Loads and returns a saved checkpoint payload.
        Returns None if the checkpoint does not exist.
        """
        filepath = os.path.join(self.storage_dir, f"checkpoint_{checkpoint_id}.json")
        if not os.path.exists(filepath):
            print(f"[ROLLBACK] Checkpoint '{checkpoint_id}' not found at {filepath}")
            return None
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                payload = json.load(f)
            print(f"[ROLLBACK] Checkpoint '{checkpoint_id}' successfully loaded from {filepath}")
            return payload.get("data")
        except Exception as e:
            print(f"[ROLLBACK] [ERROR] Failed to load checkpoint '{checkpoint_id}': {e}")
            return None

    def list_checkpoints(self) -> Dict[str, str]:
        """Lists all active saved checkpoint IDs and their paths."""
        checkpoints = {}
        for filename in os.listdir(self.storage_dir):
            if filename.startswith("checkpoint_") and filename.endswith(".json"):
                cid = filename.replace("checkpoint_", "").replace(".json", "")
                checkpoints[cid] = os.path.join(self.storage_dir, filename)
        return checkpoints

    def remove_checkpoint(self, checkpoint_id: str) -> bool:
        """Deletes a saved checkpoint file."""
        filepath = os.path.join(self.storage_dir, f"checkpoint_{checkpoint_id}.json")
        if os.path.exists(filepath):
            os.remove(filepath)
            print(f"[ROLLBACK] Checkpoint '{checkpoint_id}' successfully deleted.")
            return True
        return False
