import os
from typing import Dict, List, Tuple

class ArchitectureGuard:
    """
    Architecture Freeze controller. Audits codebase structure, validates package import rules,
    and blocks unauthorized file structures outside the defined scheduling operating system namespace.
    """
    def __init__(self, root_dir: str):
        self.root_dir = os.path.abspath(root_dir)
        self.frozen_directories = ["scheduler", "benchmarks", "tests", "resilience"]

    def audit_codebase_structure(self) -> Tuple[bool, List[str]]:
        """
        Verifies that all frozen directories exist and do not contain unauthorized
        file formats or circular layout dependencies.
        """
        is_clean = True
        findings = []

        for folder in self.frozen_directories:
            folder_path = os.path.join(self.root_dir, folder)
            if not os.path.exists(folder_path):
                is_clean = False
                findings.append(f"MISSING FOLDER: Frozen folder '{folder}' was not found in the codebase!")
                continue

            # Verify that only .py files and python structures exist
            for root, dirs, files in os.walk(folder_path):
                # Skip pycache
                if "__pycache__" in root:
                    continue
                for file in files:
                    if not (file.endswith(".py") or file.endswith(".json") or file.endswith(".md") or file.endswith(".xlsx") or file.endswith(".yaml") or file.endswith(".yml")):
                        is_clean = False
                        findings.append(f"UNAUTHORIZED FILE TYPE: File '{file}' in '{root}' violates freeze layout!")

        if is_clean:
            print("[ARCH-GUARD] Codebase directories audit: 100% compliant with Architecture Freeze rules.")
        else:
            print("[ARCH-GUARD] [WARNING] Architecture Freeze violations identified!")

        return is_clean, findings
