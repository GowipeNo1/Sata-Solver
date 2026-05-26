from typing import List, Dict, Any, Tuple

class DeltaScheduler:
    """
    Accepts and standardizes localized changes (delta incidents), such as a room going offline
    or a faculty member taking leave at specific timeslots.
    """
    def __init__(self):
        self.incidents: List[Dict[str, Any]] = []

    def register_room_outage(self, room_id: str, day: int, start_period: int, end_period: int) -> None:
        """Logs a room outage incident."""
        self.incidents.append({
            "type": "ROOM_OUTAGE",
            "room_id": room_id,
            "day": day,
            "start_period": start_period,
            "end_period": end_period
        })
        print(f"[DELTA-SCHEDULER] Room Outage registered: '{room_id}' offline Day {day} periods {start_period}-{end_period}.")

    def register_faculty_leave(self, faculty_id: str, day: int, start_period: int, end_period: int) -> None:
        """Logs a faculty leave incident."""
        self.incidents.append({
            "type": "FACULTY_LEAVE",
            "faculty_id": faculty_id,
            "day": day,
            "start_period": start_period,
            "end_period": end_period
        })
        print(f"[DELTA-SCHEDULER] Faculty Leave registered: '{faculty_id}' on leave Day {day} periods {start_period}-{end_period}.")

    def identify_affected_blocks(
        self,
        solution_grid: Dict[str, Any],
        calendar: Any,
        subjects_dict: Dict[str, Any]
    ) -> List[Tuple[str, str, int]]:
        """
        Identifies and returns all active timetable blocks (section_id, subject_id, block_idx)
        that are directly affected by the registered delta incidents.
        """
        affected = []
        periods_per_day = calendar.periods_per_day

        for incident in self.incidents:
            i_type = incident["type"]
            day = incident["day"]
            start_p = incident["start_period"]
            end_p = incident["end_period"]

            # Map day and periods range to timeslot indices
            clashing_slots = set()
            for p in range(start_p, end_p + 1):
                slot_id = day * periods_per_day + p
                clashing_slots.add(slot_id)

            for sec_id, sub_dict in solution_grid.items():
                for sub_id, blocks in sub_dict.items():
                    for block_idx, block in enumerate(blocks):
                        if block.get("presence") == 1:
                            start_slot = block["start_slot"]
                            duration = block["duration"]
                            assigned_room = block["room_id"]

                            # Check if timeslot overlaps with incident window
                            block_slots = set(range(start_slot, start_slot + duration))
                            has_time_overlap = not block_slots.isdisjoint(clashing_slots)

                            if has_time_overlap:
                                is_affected = False
                                
                                if i_type == "ROOM_OUTAGE" and assigned_room == incident["room_id"]:
                                    is_affected = True
                                elif i_type == "FACULTY_LEAVE":
                                    # Check if this subject is taught by the leave faculty
                                    sub = subjects_dict.get(sub_id)
                                    if sub and incident["faculty_id"] in sub.faculty_ids:
                                        is_affected = True

                                if is_affected:
                                    key = (sec_id, sub_id, block_idx)
                                    if key not in affected:
                                        affected.append(key)
                                        print(f"  [DELTA-SCHEDULER] Affected block identified: Section '{sec_id}', Sub '{sub_id}' block {block_idx}.")

        return affected
