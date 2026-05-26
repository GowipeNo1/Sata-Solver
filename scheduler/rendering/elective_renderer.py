from typing import List, Dict, Tuple, Any, Optional
from scheduler.domain_models.models import ElectiveGroup

class ElectiveRenderer:
    """
    Renders synchronized elective group blocks into a single consolidated cell view,
    e.g., 'LANGUAGE ELECTIVE BLOCK (French / German / Japanese)'.
    """
    def __init__(self, elective_groups: List[ElectiveGroup]):
        self.elective_groups = elective_groups or []
        self.all_elective_subject_ids = set()
        for eg in self.elective_groups:
            for sub_id in eg.subject_ids:
                self.all_elective_subject_ids.add(sub_id)

    def render_elective_cell(
        self,
        solver: Any,
        section_id: str,
        ts_id: int,
        occupancy: Dict[Tuple[str, str, int], Any],
        rooms_vars: Dict[Tuple[str, str, int, str], Any],
        intervals: Dict[str, Dict[str, List[Dict[str, Any]]]]
    ) -> Optional[Any]:
        """
        Formats active elective block events into a clean consolidated GridCell representation.
        """
        from scheduler.rendering.timetable_grid_renderer import GridCell

        for eg in self.elective_groups:
            occ_key = (section_id, eg.id, ts_id)
            if occ_key in occupancy:
                if solver.Value(occupancy[occ_key]) == 1:
                    # Collect active room designations per sub-subject
                    rooms_desc = []
                    for sub_id in eg.subject_ids:
                        sub_blocks = intervals[section_id].get(sub_id, [])
                        for block_idx, block in enumerate(sub_blocks):
                            start_val = solver.Value(block["start"])
                            end_val = solver.Value(block["end"])
                            if start_val <= ts_id < end_val:
                                for k, v in rooms_vars.items():
                                    if k[0] == section_id and k[1] == sub_id and k[2] == block_idx:
                                        if solver.Value(v) == 1:
                                            rooms_desc.append(f"{sub_id} in {k[3]}")
                                            break
                                break
                    
                    # Return rich GridCell
                    return GridCell(
                        cell_type="ELECTIVE",
                        subject_code=eg.id,
                        subject_name=eg.name.upper(),
                        is_shared=eg.synchronized,
                        is_elective=True,
                        elective_subjects=rooms_desc if rooms_desc else eg.subject_ids,
                        subject_id=eg.id
                    )
        return None

    def render_elective_slot(
        self,
        solver: Any,
        section_id: str,
        ts_id: int,
        occupancy: Dict[Tuple[str, str, int], Any],
        rooms_vars: Dict[Tuple[str, str, int, str], Any],
        intervals: Dict[str, Dict[str, List[Dict[str, Any]]]]
    ) -> str:
        """
        Legacy wrapper. Formats active elective block events into text.
        """
        cell = self.render_elective_cell(solver, section_id, ts_id, occupancy, rooms_vars, intervals)
        return str(cell) if cell else ""
