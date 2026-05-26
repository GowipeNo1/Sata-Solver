import inspect
from typing import Dict, List, Tuple, Any
from scheduler.domain_models.models import Subject, Faculty, Room, Section

class SemanticConsistencyChecker:
    """
    Enforces semantic alignment. Inspects Pydantic domain models to assert that no
    structural drift has occurred in model attributes.
    """
    def __init__(self):
        self.expected_signatures = {
            "Subject": ["id", "code", "name", "type", "priority", "weekly_hours", "contiguous_required", "faculty_ids"],
            "Faculty": ["id", "name", "department", "unavailable_windows", "preferred_windows", "max_daily_load", "max_weekly_load"],
            "Room": ["id", "name", "type", "capacity", "building"],
            "Section": ["id", "name", "student_count", "core_subject_ids"]
        }

    def audit_domain_ontologies(self) -> Tuple[bool, List[str]]:
        """
        Reflectively audits the compiled Pydantic models to assert signature matches.
        """
        is_consistent = True
        warnings = []

        models = {
            "Subject": Subject,
            "Faculty": Faculty,
            "Room": Room,
            "Section": Section
        }

        for name, cls in models.items():
            # Get Pydantic model fields
            fields = list(cls.model_fields.keys())
            expected = self.expected_signatures[name]
            
            # Check if all expected fields are present
            missing = set(expected) - set(fields)
            if missing:
                is_consistent = False
                warn_msg = f"ONTOLOGY DRIFT: Pydantic model '{name}' is missing expected core fields: {missing}."
                warnings.append(warn_msg)
                print(f"[SEMANTIC-CHECK] [CRITICAL] {warn_msg}")

        if is_consistent:
            print("[SEMANTIC-CHECK] Reflective ontology checks: 100% compliant with expected schema mappings.")
        else:
            print("[SEMANTIC-CHECK] [WARNING] Schema drift warnings found!")

        return is_consistent, warnings
