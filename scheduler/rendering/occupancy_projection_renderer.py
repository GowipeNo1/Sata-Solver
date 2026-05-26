from typing import Dict, Any, List
from scheduler.domain_models.canonical_ontology import InstitutionalEvent

class OccupancyProjectionRenderer:
    """
    Computes global capacity utilization metrics for cohorts, instructors, and rooms.
    """
    def __init__(self, periods_per_day: int, days_per_week: int):
        self.periods_per_day = periods_per_day
        self.days_per_week = days_per_week
        self.total_slots = periods_per_day * days_per_week

    def calculate_utilization_rates(
        self,
        solved_assignments: Dict[str, Dict[str, Any]],
        events_dict: Dict[str, InstitutionalEvent],
        instances_duration: Dict[str, int],
        room_ids: List[str]
    ) -> Dict[str, float]:
        """
        Computes occupancy percentage rates for rooms based on active bookings.
        """
        room_busy_slots = {rid: 0 for rid in room_ids}

        for inst_id, assign in solved_assignments.items():
            room_id = assign["room_id"]
            duration = instances_duration[inst_id]
            
            if room_id in room_busy_slots:
                room_busy_slots[room_id] += duration

        rates = {}
        for rid, busy in room_busy_slots.items():
            rates[rid] = (busy / self.total_slots) * 100.0
            
        return rates
