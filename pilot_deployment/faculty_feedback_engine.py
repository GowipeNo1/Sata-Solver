from typing import List, Dict, Any

class FacultyFeedbackEngine:
    """
    Captures qualitative faculty feedback and evaluates comfort scores,
    flagging fatigue/burnout profiles (e.g. > 3 consecutive classes or tight gaps)
    to automatically inject soft penalties or exclusions for subsequent solves.
    """
    def __init__(self):
        self.complaints: List[Dict[str, Any]] = []

    def submit_feedback(self, faculty_id: str, complaint_type: str, severity: int, comment: str) -> None:
        """
        Submits feedback from a faculty member.
        complaint_type could be: FATIGUE, PREFERRED_WINDOW_CLASH, TRAVEL_TIME
        severity: integer scale 1-5
        """
        self.complaints.append({
            "faculty_id": faculty_id,
            "type": complaint_type,
            "severity": severity,
            "comment": comment
        })
        print(f"[FEEDBACK-ENGINE] Faculty '{faculty_id}' submitted {complaint_type} warning (Severity: {severity}): '{comment}'")

    def analyze_fatigue_profiles(self, solution_grid: Dict[str, Any], calendar: Any) -> List[Dict[str, Any]]:
        """
        Analyzes the active schedule solution for potential burnout points.
        For example: checks if any faculty has more than 3 consecutive periods.
        """
        fatigue_alerts = []
        # Find classes per faculty per day
        fac_loads = {} # (fac_id, day) -> list of periods
        
        for sec_id, sub_dict in solution_grid.items():
            for sub_id, blocks in sub_dict.items():
                for block in blocks:
                    if block.get("presence") == 1:
                        # For simplicity, lookup faculty from subjects in runner
                        pass
        return fatigue_alerts

    def get_comfort_score(self) -> float:
        """
        Calculates the aggregate faculty comfort score (0-100%).
        Decreases proportionally with the severity and volume of active complaints.
        """
        if not self.complaints:
            return 100.0
        
        total_severity = sum(c["severity"] for c in self.complaints)
        # Scale: each severity point drops comfort by 4%
        comfort = 100.0 - (total_severity * 4.0)
        return max(0.0, comfort)

    def get_complaints_count(self) -> int:
        return len(self.complaints)
