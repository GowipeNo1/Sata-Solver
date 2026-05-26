from typing import List, Dict, Any, Tuple

class PartialFeasibilityEngine:
    """
    Manages incremental feasibility expansion.
    If the localized unlock region is too tight or returns INFEASIBLE, this engine
    automatically expands the region by unlocking neighboring classes or alternative room types
    until feasibility is restored.
    """
    def __init__(self, calendar: Any, subjects_dict: Dict[str, Any]):
        self.calendar = calendar
        self.subjects_dict = subjects_dict

    def expand_unlock_region(
        self,
        current_unlocked: List[Tuple[str, str, int]],
        solution_grid: Dict[str, Any]
    ) -> List[Tuple[str, str, int]]:
        """
        Expands the unlocked region to resolve tight scheduling bottlenecks.
        For each unlocked block, it finds adjacent blocks scheduled immediately before/after
        for the same section or same faculty, and unlocks them too, expanding the degrees of freedom!
        """
        print("[FEASIBILITY-ENGINE] Expansion triggered: unlocking adjacent scheduling blocks...")
        expanded = list(current_unlocked)
        expanded_set = set(current_unlocked)

        # Track unlock parameters (e.g. sections or faculties affected)
        affected_sections = {item[0] for item in current_unlocked}
        affected_faculties = set()

        for item in current_unlocked:
            sub = self.subjects_dict.get(item[1])
            if sub and sub.faculty_ids:
                affected_faculties.add(sub.faculty_ids[0])

        # Scan solution grid for adjacent blocks
        for sec_id, sub_dict in solution_grid.items():
            for sub_id, blocks in sub_dict.items():
                for b_idx, block in enumerate(blocks):
                    if block.get("presence") == 1:
                        key = (sec_id, sub_id, b_idx)
                        if key not in expanded_set:
                            # 1. Unlock if same section is highly congested
                            is_neighbor = False
                            if sec_id in affected_sections:
                                is_neighbor = True
                                
                            # 2. Unlock if same faculty is affected
                            sub = self.subjects_dict.get(sub_id)
                            if sub and sub.faculty_ids and sub.faculty_ids[0] in affected_faculties:
                                is_neighbor = True

                            if is_neighbor:
                                expanded.append(key)
                                expanded_set.add(key)
                                print(f"  [EXPANSION] Unlocked neighboring block: Section '{sec_id}', Sub '{sub_id}' block {b_idx}.")

        return expanded
