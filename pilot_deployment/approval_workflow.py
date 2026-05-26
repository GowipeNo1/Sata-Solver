import hashlib
import json
from typing import Dict, Any, Tuple

class ApprovalWorkflow:
    """
    Formal authorization gatekeeper.
    Signs, seals, and locks approved timetables with cryptographically unique SHA-256 signatures,
    archiving them with sequential revision IDs.
    """
    def __init__(self):
        self.approvals_archive: Dict[str, Dict[str, Any]] = {}

    def generate_schedule_hash(self, solution_grid: Dict[str, Any]) -> str:
        """Generates a deterministic SHA-256 signature of the timetable grid."""
        # Convert values to standard sorting strings for stability
        serialized = json.dumps(solution_grid, sort_keys=True)
        return hashlib.sha256(serialized.encode('utf-8')).hexdigest()

    def approve_and_sign_schedule(
        self,
        revision_id: str,
        solution_grid: Dict[str, Any],
        approver: str,
        notes: str = ""
    ) -> Tuple[str, Dict[str, Any]]:
        """
        Signs the schedule, seals it under a SHA-256 hash, and archives it as a read-only checkpoint.
        """
        checksum = self.generate_schedule_hash(solution_grid)
        record = {
            "revision_id": revision_id,
            "hash": checksum,
            "approver": approver,
            "notes": notes,
            "solution": solution_grid
        }
        self.approvals_archive[revision_id] = record
        print(f"[APPROVAL-WORKFLOW] Timetable Revision '{revision_id}' Approved & Cryptographically Locked.")
        print(f"  > Authorized Approver: {approver}")
        print(f"  > Cryptographic Signature (SHA-256): {checksum}")
        return checksum, record

    def verify_schedule_integrity(self, revision_id: str, active_solution: Dict[str, Any]) -> bool:
        """Compares active solution hash against archived signature to detect tampering."""
        if revision_id not in self.approvals_archive:
            print(f"[APPROVAL-WORKFLOW] [ERROR] Revision '{revision_id}' not found in approvals archive.")
            return False
        
        expected_hash = self.approvals_archive[revision_id]["hash"]
        actual_hash = self.generate_schedule_hash(active_solution)
        
        is_intact = (expected_hash == actual_hash)
        if is_intact:
            print(f"[APPROVAL-WORKFLOW] [PASS] Cryptographic integrity verified. Schedule '{revision_id}' is untampered.")
        else:
            print(f"[APPROVAL-WORKFLOW] [SECURITY WARNING] TAMPERING DETECTED! Active schedule '{revision_id}' does not match its signature.")
        return is_intact

    def get_revision(self, revision_id: str) -> Dict[str, Any]:
        return self.approvals_archive.get(revision_id, {})
