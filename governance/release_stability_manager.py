import hashlib
import json
import os
from typing import Dict, Any, Tuple

class ReleaseStabilityManager:
    """
    Archives stable production releases, signs them under SHA-256 cryptographic signatures,
    and issues the formal Institutional Release Stability Certificate.
    """
    def __init__(self, target_dir: str = "releases_archive"):
        self.target_dir = os.path.abspath(target_dir)
        os.makedirs(self.target_dir, exist_ok=True)

    def issue_release_certificate(
        self,
        version_id: str,
        safety_reports: Dict[str, Any],
        authorizer: str
    ) -> str:
        """
        Synthesizes the safety audit reports, locks them with a SHA-256 hash signature,
        and saves the Release Stability Certificate document to disk.
        """
        payload = {
            "version_id": version_id,
            "authorizer": authorizer,
            "timestamp": "2026-05-25T00:25:00Z",  # Locked baseline clock
            "safety_reports": safety_reports
        }

        # Generate cryptographic signature
        serialized = json.dumps(payload, sort_keys=True)
        signature = hashlib.sha256(serialized.encode('utf-8')).hexdigest()
        payload["cryptographic_signature"] = signature

        filepath = os.path.join(self.target_dir, f"certificate_v_{version_id}.json")
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(payload, f, indent=4)

        print(f"\n[RELEASE-MANAGER] ===============================================")
        print(f"[RELEASE-MANAGER] === RELEASE STABILITY CERTIFICATE ISSUED =======")
        print(f"[RELEASE-MANAGER] ===============================================")
        print(f"  > Target Version ID:  v_{version_id}")
        print(f"  > Authorizing Body:   {authorizer}")
        print(f"  > SHA-256 Signature:  {signature}")
        print(f"  > Archived File:      {filepath}")
        print(f"[RELEASE-MANAGER] ===============================================\n")
        
        return filepath
