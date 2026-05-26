import json
from typing import Dict, List, Tuple, Any
from ortools.sat.python import cp_model

class InfeasibilityAnalyzer:
    """
    Rigorously analyzes CP-SAT model infeasibilities using assumption literals
    to extract the minimal UNSAT core and formulate conflict graph explanations.
    """
    def __init__(self, model: cp_model.CpModel):
        self.model = model
        self.assumptions: List[Any] = []
        self.assumption_meta: Dict[int, Dict[str, Any]] = {}

    def register_assumption(self, variable: Any, category: str, metadata: Dict[str, Any]):
        """Registers a boolean variable as an assumption and stores its metadata description."""
        self.assumptions.append(variable)
        self.assumption_meta[variable.Index()] = {
            "category": category,
            "metadata": metadata
        }

    def get_assumptions(self) -> List[Any]:
        """Returns the registered assumption variables list."""
        return self.assumptions

    def analyze(self, solver: cp_model.CpSolver) -> Dict[str, Any]:
        """
        Queries the solver's SufficientAssumptionsForInfeasibility to extract the core.
        Formats and returns a structured telemetry dictionary explaining the conflict.
        """
        unsat_core_indices = solver.SufficientAssumptionsForInfeasibility()
        
        # 1. Compile list of triggered conflict reasons
        explanations = []
        categories = set()
        
        for idx in unsat_core_indices:
            if idx in self.assumption_meta:
                meta_item = self.assumption_meta[idx]
                explanations.append(meta_item)
                categories.add(meta_item["category"])

        # 2. Formulate conflict attribution summary
        conflicts_summary = []
        
        for category in categories:
            items_in_category = [item["metadata"] for item in explanations if item["category"] == category]
            
            if category == "FACULTY_COLLISION":
                # Group by faculty ID
                for item in items_in_category:
                    conflicts_summary.append({
                        "constraint": "FacultyOverlap",
                        "faculty": item.get("faculty_id"),
                        "conflicts": item.get("slots", [])
                    })
            elif category == "ROOM_CAPACITY":
                for item in items_in_category:
                    conflicts_summary.append({
                        "constraint": "RoomCapacity",
                        "section": item.get("section_id"),
                        "room": item.get("room_id"),
                        "details": f"Section capacity ({item.get('student_count')}) exceeds room capacity ({item.get('room_capacity')})"
                    })
            elif category == "SYNC_CONFLICT":
                for item in items_in_category:
                    conflicts_summary.append({
                        "constraint": "SynchronizationGroup",
                        "sync_group": item.get("sync_group"),
                        "details": f"Synchronization conflict due to non-overlapping availability: {item.get('reason')}"
                    })
            elif category == "INTERVAL_OVERFLOW":
                for item in items_in_category:
                    conflicts_summary.append({
                        "constraint": "IntervalOverflow",
                        "subject": item.get("subject_id"),
                        "details": f"Weekly contiguous duration requirement ({item.get('duration')}) exceeds calendar day limits ({item.get('day_limit')})"
                    })
            elif category == "LUNCH_BLOCK":
                for item in items_in_category:
                    conflicts_summary.append({
                        "constraint": "LunchProtection",
                        "section": item.get("section_id"),
                        "conflicts": item.get("periods", [])
                    })
            else:
                conflicts_summary.append({
                    "constraint": "GenericConflict",
                    "details": items_in_category
                })

        return {
            "status": "INFEASIBLE",
            "unsat_core_size": len(unsat_core_indices),
            "diagnostics": conflicts_summary,
            "reasons_extracted": len(explanations)
        }

    def export_report(self, filepath: str, telemetry: Dict[str, Any]):
        """Exports the diagnostic analysis report to a JSON file."""
        with open(filepath, 'w') as f:
            json.dump(telemetry, f, indent=4)
        print(f"[DIAGNOSTICS] Conflict telemetry successfully exported to {filepath}")
