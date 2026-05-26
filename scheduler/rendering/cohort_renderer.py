from typing import List, Dict, Tuple, Any, Optional
from scheduler.domain_models.models import CohortGroup, Subject, SharedTeachingBlock

class CohortRenderer:
    """
    Renders shared cohort courses, appending synchronization indicators
    like '[Shared with BDA + CC]' to constituent section views.
    """
    def __init__(self, cohort_groups: List[CohortGroup], shared_blocks: List[SharedTeachingBlock] = None):
        self.cohort_groups = cohort_groups or []
        self.shared_blocks = shared_blocks or []
        self.shared_subject_ids = {sb.subject_id for sb in self.shared_blocks}

    def is_subject_shared(self, subject_id: str) -> bool:
        """
        Helper checking if the subject resides inside a cohort group teaching catalog.
        """
        return subject_id in self.shared_subject_ids

    def render_cohort_cell(
        self,
        solver: Any,
        section_id: str,
        ts_id: int,
        occupancy: Dict[Tuple[str, str, int], Any],
        rooms_vars: Dict[Tuple[str, str, int, str], Any],
        intervals: Dict[str, Dict[str, List[Dict[str, Any]]]],
        subjects_dict: Dict[str, Subject]
    ) -> Optional[Any]:
        """
        Scans cohort mappings and formats active shared blocks into rich GridCell objects.
        """
        from scheduler.rendering.timetable_grid_renderer import GridCell

        for cg in self.cohort_groups:
            if section_id not in cg.section_ids:
                continue

            # Find the other sections sharing this cohort
            other_sections = [sec for sec in cg.section_ids if sec != section_id]

            # Scan active shared blocks for this cohort group
            for sub_id, subject in subjects_dict.items():
                if not self.is_subject_shared(sub_id):
                    continue
                
                occ_key = (section_id, sub_id, ts_id)
                if occ_key in occupancy:
                    if solver.Value(occupancy[occ_key]) == 1:
                        # Ensure it belongs to a shared block structure
                        active_room = ""
                        blocks = intervals[section_id].get(sub_id, [])
                        for block_idx, block in enumerate(blocks):
                            # Ensure this is a shared interval variable
                            if block.get("shared_block_id") is None:
                                continue
                            start_val = solver.Value(block["start"])
                            end_val = solver.Value(block["end"])
                            if start_val <= ts_id < end_val:
                                for k, v in rooms_vars.items():
                                    if k[0] == section_id and k[1] == sub_id and k[2] == block_idx:
                                        if solver.Value(v) == 1:
                                            active_room = k[3]
                                            break
                                break

                        # Even if no room is assigned yet, render the block!
                        # We return a rich cell containing the sharing list and other details
                        return GridCell(
                            cell_type="COHORT",
                            subject_code=subject.code,
                            subject_name=subject.name,
                            faculties=subject.faculty_ids,
                            room=active_room,
                            is_shared=True,
                            shared_with=other_sections,
                            subject_id=subject.id,
                            room_id=active_room
                        )

        return None

    def render_cohort_slot(
        self,
        solver: Any,
        section_id: str,
        ts_id: int,
        occupancy: Dict[Tuple[str, str, int], Any],
        rooms_vars: Dict[Tuple[str, str, int, str], Any],
        intervals: Dict[str, Dict[str, List[Dict[str, Any]]]],
        subjects_dict: Dict[str, Subject]
    ) -> str:
        """
        Legacy wrapper. Formats active shared blocks with multi-section tags as text.
        """
        cell = self.render_cohort_cell(solver, section_id, ts_id, occupancy, rooms_vars, intervals, subjects_dict)
        return str(cell) if cell else ""
