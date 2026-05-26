from ortools.sat.python import cp_model
from typing import Dict, List, Tuple, Any
from scheduler.domain_models.models import Section, Subject, Room

class RoomVariableFactory:
    """
    Creates room assignment decision variables, validating physical capacities
    and specialized laboratory requirement bounds.
    """
    def __init__(self, model: cp_model.CpModel, rooms: List[Room]):
        self.model = model
        self.rooms = rooms
        self.rooms_dict = {room.id: room for room in rooms}

    def create_room_assignments(
        self,
        sections: List[Section],
        subjects_dict: Dict[str, Subject],
        section_intervals: Dict[str, Dict[str, List[Dict[str, Any]]]]
    ) -> Dict[Tuple[str, str, int, str], cp_model.IntVar]:
        """
        Creates Boolean assignment variables for each (section, subject, block_idx, room_id).
        Restricts domain to allowed rooms (capacity checks, lab requirement matching).
        """
        room_allocations = {}

        for section in sections:
            for sub_id in section.core_subject_ids:
                subject = subjects_dict[sub_id]
                blocks = section_intervals[section.id][sub_id]

                # Determine the set of valid rooms for this subject-section pair
                valid_rooms = []
                for room in self.rooms:
                    # 1. Capacity Check: Student count cannot exceed room capacity
                    if section.student_count > room.capacity:
                        continue
                    
                    # 2. Lab Check: Subject requiring lab must use LABORATORY rooms
                    # Normalize RoomType enum vs raw string comparison
                    room_type_str = room.type.value if hasattr(room.type, "value") else str(room.type)
                    if subject.requires_lab and room_type_str != "LABORATORY":
                        continue
                    
                    # 3. Explicit allowed rooms filter
                    if subject.allowed_room_ids and room.id not in subject.allowed_room_ids:
                        continue
                        
                    valid_rooms.append(room.id)
                print(f"[DEBUG] Subject '{sub_id}' for Section '{section.id}' has valid rooms: {valid_rooms}")

                # For each lecture block, create selection variables
                for block_idx, block in enumerate(blocks):
                    presence = block["presence"]
                    room_vars = []
                    
                    for r_id in valid_rooms:
                        name = f"room_{section.id}_{sub_id}_b{block_idx}_r{r_id}"
                        b_var = self.model.NewBoolVar(name)
                        room_allocations[(section.id, sub_id, block_idx, r_id)] = b_var
                        room_vars.append(b_var)

                    # Exactly one room must be assigned if the block is scheduled
                    if room_vars:
                        self.model.Add(sum(room_vars) == presence)
                    else:
                        # If no valid rooms exist, this block cannot be scheduled
                        self.model.Add(presence == 0)

        return room_allocations
