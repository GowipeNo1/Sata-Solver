from ortools.sat.python import cp_model
from typing import Dict, List, Tuple, Any
from scheduler.domain_models.models import (
    ElectiveGroup, Subject, Section, Room, AcademicCalendar
)
from scheduler.variable_generation.interval_factory import IntervalFactory

class ElectiveVariableFactory:
    """
    Handles variable generation and occupancy channelling for ElectiveGroups.
    Generates a single anchor interval representing the group block for the section,
    creates time-locked sub-intervals for each elective subject, and maps room assignments.
    """
    def __init__(self, model: cp_model.CpModel, calendar: AcademicCalendar, rooms: List[Room]):
        self.model = model
        self.calendar = calendar
        self.rooms = rooms
        self.interval_factory = IntervalFactory(model, calendar)
        self.total_slots = len(calendar.time_slots)

    def create_elective_group_variables(
        self,
        section: Section,
        elective_group: ElectiveGroup,
        subjects_dict: Dict[str, Subject],
        intervals: Dict[str, Dict[str, List[Dict[str, Any]]]],
        occupancy: Dict[Tuple[str, str, int], cp_model.IntVar],
        room_allocations: Dict[Tuple[str, str, int, str], cp_model.IntVar]
    ) -> List[Dict[str, Any]]:
        """
        Creates anchor intervals for the ElectiveGroup, generates sub-intervals for each
        elective subject time-locked to the anchor, channels occupancy variables,
        and generates room assignments.
        """
        # 1. Generate anchor intervals for the group
        anchor_intervals = []
        duration = elective_group.contiguous_required
        num_blocks = elective_group.weekly_hours // duration
        remaining_hours = elective_group.weekly_hours % duration

        block_idx = 0
        for b in range(num_blocks):
            name = f"ELECTIVE_ANCHOR_{section.id}_{elective_group.id}_b{block_idx}"
            block_data = self.interval_factory._create_contiguous_block(
                name=name,
                duration=duration,
                is_optional=False
            )
            anchor_intervals.append(block_data)
            block_idx += 1

        for h in range(remaining_hours):
            name = f"ELECTIVE_ANCHOR_{section.id}_{elective_group.id}_b{block_idx}"
            block_data = self.interval_factory._create_contiguous_block(
                name=name,
                duration=1,
                is_optional=False
            )
            anchor_intervals.append(block_data)
            block_idx += 1

        # Register group anchor intervals in the global registry
        intervals[section.id][elective_group.id] = anchor_intervals

        # 2. For each elective subject, generate time-locked sub-intervals
        for sub_id in elective_group.subject_ids:
            subject = subjects_dict[sub_id]
            sub_intervals = []

            for idx, anchor_block in enumerate(anchor_intervals):
                # Create a sub-block with the same duration
                name = f"ELECTIVE_SUB_{section.id}_{sub_id}_b{idx}"
                
                # We create standard start/end IntVars and presence BoolVar, but lock them to the anchor!
                start_var = self.model.NewIntVar(0, self.total_slots, f"{name}_start")
                end_var = self.model.NewIntVar(0, self.total_slots, f"{name}_end")
                presence_var = self.model.NewBoolVar(f"{name}_presence")
                
                # Lock them mathematically to the anchor
                self.model.Add(start_var == anchor_block["start"])
                self.model.Add(end_var == anchor_block["end"])
                self.model.Add(presence_var == anchor_block["presence"])

                interval_var = self.model.NewIntervalVar(
                    start_var, anchor_block["duration"], end_var, f"{name}_interval"
                )

                sub_block_data = {
                    "interval": interval_var,
                    "start": start_var,
                    "end": end_var,
                    "presence": presence_var,
                    "duration": anchor_block["duration"],
                    "elective_group_id": elective_group.id
                }
                sub_intervals.append(sub_block_data)

            # Register sub-subject intervals in the global registry
            intervals[section.id][sub_id] = sub_intervals

        # 3. Create occupancy grid entries for both the group and sub-subjects
        # Group occupancy (used for section scheduling and conflict prevention)
        for t in range(self.total_slots):
            name = f"x_{section.id}_{elective_group.id}_ts{t}"
            occupancy[(section.id, elective_group.id, t)] = self.model.NewBoolVar(name)

            # Sub-subjects occupancy (used for faculty tracking and rendering/metrics)
            for sub_id in elective_group.subject_ids:
                sub_name = f"x_{section.id}_{sub_id}_ts{t}"
                sub_occ = self.model.NewBoolVar(sub_name)
                occupancy[(section.id, sub_id, t)] = sub_occ
                
                # Map sub-subject occupancy to group occupancy state
                self.model.Add(sub_occ == occupancy[(section.id, elective_group.id, t)])

        # 4. Generate room assignments for the individual sub-subjects
        # Since French, German, and Japanese need to run in separate classrooms!
        for sub_id in elective_group.subject_ids:
            subject = subjects_dict[sub_id]
            sub_blocks = intervals[section.id][sub_id]

            # Filter valid rooms for this specific elective subject
            valid_rooms = []
            for room in self.rooms:
                if section.student_count > room.capacity:
                    continue
                room_type_str = room.type.value if hasattr(room.type, "value") else str(room.type)
                if subject.requires_lab and room_type_str != "LABORATORY":
                    continue
                if subject.allowed_room_ids and room.id not in subject.allowed_room_ids:
                    continue
                valid_rooms.append(room.id)

            print(f"[DEBUG] Elective '{sub_id}' has valid rooms: {valid_rooms}")

            for block_idx, block in enumerate(sub_blocks):
                presence = block["presence"]
                room_vars = []

                for r_id in valid_rooms:
                    r_name = f"room_{section.id}_{sub_id}_b{block_idx}_r{r_id}"
                    b_var = self.model.NewBoolVar(r_name)
                    room_allocations[(section.id, sub_id, block_idx, r_id)] = b_var
                    room_vars.append(b_var)

                if room_vars:
                    self.model.Add(sum(room_vars) == presence)
                else:
                    self.model.Add(presence == 0)

        return anchor_intervals
