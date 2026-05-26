from typing import List, Dict, Any

class SynchronizationValidationError(Exception):
    pass

class SynchronizationValidator:
    """
    Checks that parallel synchronized sessions (joint courses, electives) share the same timeslots.
    """
    @staticmethod
    def validate_synchronization(
        solved_assignments: Dict[str, Dict[str, Any]],
        sync_groups: List[List[str]]  # Lists of synchronized instance IDs
    ) -> float:
        """
        Calculates and returns a synchronization alignment score (0.0 to 1.0).
        """
        if not sync_groups:
            return 1.0
            
        success_count = 0
        for group in sync_groups:
            if not group:
                success_count += 1
                continue
                
            # Filter members of the group that are in solved_assignments
            scheduled_members = [inst_id for inst_id in group if inst_id in solved_assignments]
            
            # Case 1: None of the members in the sync group are scheduled
            if not scheduled_members:
                success_count += 1
                continue
                
            # Case 2: Some are scheduled, but not all
            if len(scheduled_members) != len(group):
                # Synchronization drift: some sections have the course scheduled, others do not.
                continue
                
            # Case 3: All are scheduled, verify they have identical timeslots (start and end)
            first_id = group[0]
            first_assign = solved_assignments[first_id]
            first_start = first_assign["start_slot"]
            first_end = first_assign["end_slot"]
            first_duration = first_end - first_start
            
            group_success = True
            for inst_id in group[1:]:
                assign = solved_assignments[inst_id]
                if assign["start_slot"] != first_start or (assign["end_slot"] - assign["start_slot"]) != first_duration:
                    group_success = False
                    break
                    
            if group_success:
                success_count += 1
                
        return success_count / len(sync_groups)

