from typing import List, Dict, Tuple, Any, Optional
from scheduler.domain_models.models import Subject
from scheduler.rendering.cohort_renderer import CohortRenderer

class SharedIntervalRenderer:
    """
    Renders standard (individual section) intervals, synchronized parallel JOINT courses (J-codes),
    and general shared institutional interval variables.
    """
    def __init__(self):
        pass

    def render_standard_cell(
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
        Scans standard and joint active slots for a section at ts_id,
        returning a rich GridCell or None if free.
        """
        from scheduler.rendering.timetable_grid_renderer import GridCell

        for sub_id, sub in subjects_dict.items():
            # Standard renderer handles subjects that are NOT cohort or group-based electives.
            # We filter those out since they have their own dedicated renderers.
            occ_key = (section_id, sub_id, ts_id)
            if occ_key in occupancy:
                if solver.Value(occupancy[occ_key]) == 1:
                    # Retrieve assigned room
                    active_room = ""
                    blocks = intervals[section_id].get(sub_id, [])
                    for block_idx, block in enumerate(blocks):
                        start_val = solver.Value(block["start"])
                        end_val = solver.Value(block["end"])
                        if start_val <= ts_id < end_val:
                            for k, v in rooms_vars.items():
                                if k[0] == section_id and k[1] == sub_id and k[2] == block_idx:
                                    if solver.Value(v) == 1:
                                        active_room = k[3]
                                        break
                            break

                    is_joint = bool(sub.sync_group)
                    cell_type = "STANDARD" if not is_joint else "STANDARD" # Keep type as STANDARD but enrich with metadata
                    
                    return GridCell(
                        cell_type=cell_type,
                        subject_code=sub.code,
                        subject_name=sub.name,
                        faculties=sub.faculty_ids,
                        room=active_room,
                        is_shared=is_joint,
                        shared_with=[sub.sync_group] if is_joint else [],
                        subject_id=sub.id,
                        room_id=active_room
                    )
        return None
