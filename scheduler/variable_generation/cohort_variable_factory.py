from ortools.sat.python import cp_model
from typing import Dict, List, Tuple, Any, Set
from scheduler.domain_models.models import (
    CohortGroup, SharedTeachingBlock, Subject, Section, Room, AcademicCalendar
)
from scheduler.variable_generation.interval_factory import IntervalFactory

class CohortVariableFactory:
    """
    Creates CP-SAT IntervalVar and room assignment variables for SharedTeachingBlocks,
    and handles occupancy grid channelling across all constituent sections of a cohort.
    """
    def __init__(self, model: cp_model.CpModel, calendar: AcademicCalendar, rooms: List[Room]):
        self.model = model
        self.calendar = calendar
        self.rooms = rooms
        self.interval_factory = IntervalFactory(model, calendar)
        self.total_slots = len(calendar.time_slots)

    def create_shared_intervals(
        self,
        shared_block: SharedTeachingBlock
    ) -> List[Dict[str, Any]]:
        """
        Generates interval variables for a SharedTeachingBlock.
        Returns a list of dictionaries with 'interval', 'start', 'end', 'presence', and 'duration'.
        """
        intervals = []
        duration = shared_block.contiguous_required
        num_blocks = shared_block.weekly_hours // duration
        remaining_hours = shared_block.weekly_hours % duration

        block_idx = 0
        for b in range(num_blocks):
            name = f"SHARED_{shared_block.id}_b{block_idx}"
            block_data = self.interval_factory._create_contiguous_block(
                name=name,
                duration=duration,
                is_optional=False
            )
            block_data["shared_block_id"] = shared_block.id
            intervals.append(block_data)
            block_idx += 1

        for h in range(remaining_hours):
            name = f"SHARED_{shared_block.id}_b{block_idx}"
            block_data = self.interval_factory._create_contiguous_block(
                name=name,
                duration=1,
                is_optional=False
            )
            block_data["shared_block_id"] = shared_block.id
            intervals.append(block_data)
            block_idx += 1

        return intervals

    def create_shared_room_assignments(
        self,
        shared_block: SharedTeachingBlock,
        cohort_group: CohortGroup,
        sections_dict: Dict[str, Section],
        shared_intervals: List[Dict[str, Any]],
        room_allocations: Dict[Tuple[str, str, int, str], cp_model.IntVar]
    ) -> Dict[Tuple[str, int, str], cp_model.IntVar]:
        """
        Creates room assignment decision variables for the SharedTeachingBlock.
        Validates physical capacities (sum of sections' student counts) and laboratory requirements.
        Maps the resulting shared room assignment variables into the standard section-based
        room_allocations registry.
        """
        total_students = sum(sections_dict[sec_id].student_count for sec_id in cohort_group.section_ids)
        
        valid_rooms = []
        for room in self.rooms:
            # Capacity Check: Total student count in cohort cannot exceed room capacity
            if total_students > room.capacity:
                continue

            # Lab Check
            room_type_str = room.type.value if hasattr(room.type, "value") else str(room.type)
            if shared_block.requires_lab and room_type_str != "LABORATORY":
                continue

            # Allowed Rooms filter
            if shared_block.allowed_room_ids and room.id not in shared_block.allowed_room_ids:
                continue

            valid_rooms.append(room.id)

        print(f"[DEBUG] Shared Block '{shared_block.id}' has valid rooms: {valid_rooms}")

        shared_room_vars = {}
        for block_idx, block in enumerate(shared_intervals):
            presence = block["presence"]
            room_vars = []

            for r_id in valid_rooms:
                name = f"room_shared_{shared_block.id}_b{block_idx}_r{r_id}"
                b_var = self.model.NewBoolVar(name)
                shared_room_vars[(shared_block.id, block_idx, r_id)] = b_var
                room_vars.append(b_var)

                # Map this shared room assignment variable to all constituent sections
                for sec_id in cohort_group.section_ids:
                    room_allocations[(sec_id, shared_block.subject_id, block_idx, r_id)] = b_var

            # Exactly one room must be assigned if the block is scheduled
            if room_vars:
                self.model.Add(sum(room_vars) == presence)
            else:
                self.model.Add(presence == 0)

        return shared_room_vars
