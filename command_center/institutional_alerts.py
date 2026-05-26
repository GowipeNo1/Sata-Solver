from typing import Dict, List, Any

class InstitutionalAlerts:
    """
    Analyzes active schedule solutions for high-level administrative constraints and flags warnings:
    1. ROOM_SATURATION: Utilization exceeds 85% at any period.
    2. FACULTY_OVERLOAD: A faculty member exceeds daily teaching slot boundaries.
    3. COHORT_CONGESTION: Sections scheduled for back-to-back classes without lunch breaks.
    """
    def __init__(self):
        self.alerts: List[Dict[str, Any]] = []

    def scan_room_saturation(self, solution_grid: Dict[str, Any], roomsCount: int, totalSlots: int) -> float:
        """
        Calculates overall room utilization and alerts if slot pressure exceeds 85%.
        """
        # slots filled
        filled_slots = 0
        for sec_id, sub_dict in solution_grid.items():
            for sub_id, blocks in sub_dict.items():
                for block in blocks:
                    if block.get("presence") == 1:
                        filled_slots += block["duration"]
        
        capacity = roomsCount * totalSlots
        utilization = filled_slots / capacity if capacity > 0 else 0.0

        if utilization > 0.85:
            alert = {
                "level": "CRITICAL",
                "category": "ROOM_SATURATION",
                "message": f"Global room pressure is critically high: {utilization*100:.1f}% saturation!"
            }
            self.alerts.append(alert)
            print(f"[ALERTS] [CRITICAL] {alert['message']}")
        elif utilization > 0.70:
            alert = {
                "level": "WARNING",
                "category": "ROOM_SATURATION",
                "message": f"High room pressure warning: {utilization*100:.1f}% utilization."
            }
            self.alerts.append(alert)
            print(f"[ALERTS] [WARNING] {alert['message']}")

        return utilization

    def scan_faculty_load(self, solution_grid: Dict[str, Any], faculties: List[Any], subjects_dict: Dict[str, Any], calendar: Any) -> None:
        """
        Checks if any faculty member teaches more than their specified daily max.
        """
        for fac in faculties:
            # fac load per day
            daily_loads = {day: 0 for day in range(calendar.days_per_week)}
            
            for sec_id, sub_dict in solution_grid.items():
                for sub_id, blocks in sub_dict.items():
                    sub = subjects_dict.get(sub_id)
                    if sub and fac.id in sub.faculty_ids:
                        for block in blocks:
                            if block.get("presence") == 1:
                                slot = block["start_slot"]
                                day = slot // calendar.periods_per_day
                                daily_loads[day] += block["duration"]
            
            for day, load in daily_loads.items():
                if load > fac.max_daily_load:
                    alert = {
                        "level": "CRITICAL",
                        "category": "FACULTY_OVERLOAD",
                        "message": f"Faculty '{fac.id}' daily load exceeds max boundary ({load}/{fac.max_daily_load} slots) on Day {day}."
                    }
                    self.alerts.append(alert)
                    print(f"[ALERTS] [CRITICAL] {alert['message']}")

    def get_all_alerts(self) -> List[Dict[str, Any]]:
        return self.alerts

    def clear(self) -> None:
        self.alerts.clear()
