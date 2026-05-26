from ortools.sat.python import cp_model
from typing import Dict, List, Tuple, Any
from scheduler.domain_models.models import Room, Subject, Section, TimeSlot

def apply_room_capacity_and_overlap(
    model: cp_model.CpModel,
    room_allocations: Dict[Tuple[str, str, int, str], cp_model.IntVar],
    intervals: Dict[str, Dict[str, List[Dict[str, Any]]]],
    rooms: List[Room],
    sections: List[Section],
    time_slots: List[TimeSlot],
    subjects_dict: Dict[str, Subject]
):
    """
    Hard Constraint:
    1. A room can host at most one distinct teaching event at any timeslot.
       Enforced using highly optimized CP-SAT AddNoOverlap on optional room intervals.
       Allows SHARED cohort classes and JOINT parallel subjects to occupy the same physical room simultaneously.
    """
    # Gather all optional intervals across unique events
    room_intervals: Dict[str, List[cp_model.IntervalVar]] = {room.id: [] for room in rooms}
    
    # Keep track of added event intervals per room to prevent duplicates
    added_event_intervals = {room.id: set() for room in rooms}

    # Synchronize room assignments for JOINT/synchronized groups
    sync_groups: Dict[Tuple[str, int], List[Tuple[str, str]]] = {}
    for section in sections:
        for sub_id in section.core_subject_ids + getattr(section, "elective_subject_ids", []):
            if sub_id not in intervals.get(section.id, {}):
                continue
            sub = subjects_dict.get(sub_id)
            if sub and sub.sync_group:
                blocks = intervals[section.id][sub_id]
                for block_idx in range(len(blocks)):
                    key = (sub.sync_group, block_idx)
                    if key not in sync_groups:
                        sync_groups[key] = []
                    sync_groups[key].append((section.id, sub_id))

    for (sync_group, block_idx), occurrences in sync_groups.items():
        if len(occurrences) > 1:
            first_sec_id, first_sub_id = occurrences[0]
            for sec_id, sub_id in occurrences[1:]:
                for room in rooms:
                    first_alloc_key = (first_sec_id, first_sub_id, block_idx, room.id)
                    curr_alloc_key = (sec_id, sub_id, block_idx, room.id)
                    if first_alloc_key in room_allocations and curr_alloc_key in room_allocations:
                        model.Add(room_allocations[first_alloc_key] == room_allocations[curr_alloc_key])

    for section in sections:
        for sub_id in section.core_subject_ids + getattr(section, "elective_subject_ids", []):
            if sub_id not in intervals.get(section.id, {}):
                continue
            blocks = intervals[section.id][sub_id]
            for block_idx, block in enumerate(blocks):
                # Determine the unique event identifier for this block
                if "shared_block_id" in block:
                    # Shared cohort teaching event (multiple sections of the same block share room)
                    event_id = f"SHARED_{block['shared_block_id']}_b{block_idx}"
                elif block.get("sync_group"):
                    # Synchronized joint class event (multiple sections of the same joint block share room)
                    event_id = f"JOINT_{block['sync_group']}_b{block_idx}"
                else:
                    # Standard independent class event (or elective sub-subject, must occupy separate rooms!)
                    event_id = f"STANDARD_{section.id}_{sub_id}_b{block_idx}"

                for room in rooms:
                    alloc_key = (section.id, sub_id, block_idx, room.id)
                    if alloc_key in room_allocations:
                        room_assigned = room_allocations[alloc_key]
                        
                        # Prevent duplicate intervals for the same event in the same room
                        if event_id not in added_event_intervals[room.id]:
                            added_event_intervals[room.id].add(event_id)
                            
                            # Create an optional interval variable representing this event's occupancy in this room
                            room_opt_interval = model.NewOptionalIntervalVar(
                                block["start"],
                                block["duration"],
                                block["end"],
                                room_assigned,
                                f"opt_room_interval_{room.id}_{event_id}"
                            )
                            room_intervals[room.id].append(room_opt_interval)

    # Enforce NoOverlap for each room
    for room in rooms:
        if room_intervals[room.id]:
            model.AddNoOverlap(room_intervals[room.id])



