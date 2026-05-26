from typing import List, Dict, Set, Tuple, Any
from pydantic import BaseModel
from scheduler.domain_models.graph_models import (
    StudentCohortNode, FacultyNode, RoomNode, InstitutionalEventNode, EventInstanceNode, RoomType, SubjectType
)

class RenderCell(BaseModel):
    is_occupied: bool = False
    subject_code: str = ""
    subject_name: str = ""
    faculties: List[str] = []
    room_name: str = ""
    cohorts: List[str] = []

    def __str__(self) -> str:
        if not self.is_occupied:
            return "FREE"
        cohorts_str = " + ".join(self.cohorts)
        facs_str = " & ".join(self.faculties)
        room_suffix = f" in {self.room_name}" if self.room_name else ""
        return f"{self.subject_code} ({facs_str}) {cohorts_str}{room_suffix}"

class ProjectionRenderer:
    """
    Renders resource-specific timetable views by projecting solved EventInstances.
    """
    def __init__(
        self,
        cohorts: List[StudentCohortNode],
        faculties: List[FacultyNode],
        rooms: List[RoomNode],
        events: List[InstitutionalEventNode],
        instances: List[EventInstanceNode],
        periods_per_day: int,
        days_per_week: int
    ):
        self.cohorts = {c.id: c for c in cohorts}
        self.faculties = {f.id: f for f in faculties}
        self.rooms = {r.id: r for r in rooms}
        self.events = {e.id: e for e in events}
        self.instances = {i.id: i for i in instances}
        self.periods_per_day = periods_per_day
        self.days_per_week = days_per_week

    def project_cohort_grid(self, cohort_id: str, solved: Dict[str, Dict[str, Any]]) -> List[List[RenderCell]]:
        """
        Projects solved event instances into a cohort's 2D grid of shape (periods, days).
        """
        grid = [[RenderCell() for _ in range(self.days_per_week)] for _ in range(self.periods_per_day)]
        
        for inst_id in sorted(solved.keys()):
            assign = solved[inst_id]
            inst = self.instances[inst_id]
            event = self.events[inst.parent_event_id]
            
            if cohort_id not in event.required_cohort_ids:
                continue
                
            start = assign["start_slot"]
            duration = inst.duration_periods
            room_id = assign["room_id"]
            
            for offset in range(duration):
                slot = start + offset
                day = slot // self.periods_per_day
                period = slot % self.periods_per_day
                
                grid[period][day] = RenderCell(
                    is_occupied=True,
                    subject_code=event.subject_code,
                    subject_name=event.name,
                    faculties=[self.faculties[fid].name for fid in event.required_faculty_ids],
                    room_name=self.rooms[room_id].name if room_id else "TBD",
                    cohorts=[self.cohorts[cid].name for cid in event.required_cohort_ids]
                )
        return grid

    def project_faculty_grid(self, faculty_id: str, solved: Dict[str, Dict[str, Any]]) -> List[List[RenderCell]]:
        """
        Projects solved event instances into a faculty member's 2D grid of shape (periods, days).
        """
        grid = [[RenderCell() for _ in range(self.days_per_week)] for _ in range(self.periods_per_day)]
        
        for inst_id in sorted(solved.keys()):
            assign = solved[inst_id]
            inst = self.instances[inst_id]
            event = self.events[inst.parent_event_id]
            
            if faculty_id not in event.required_faculty_ids:
                continue
                
            start = assign["start_slot"]
            duration = inst.duration_periods
            room_id = assign["room_id"]
            
            for offset in range(duration):
                slot = start + offset
                day = slot // self.periods_per_day
                period = slot % self.periods_per_day
                
                grid[period][day] = RenderCell(
                    is_occupied=True,
                    subject_code=event.subject_code,
                    subject_name=event.name,
                    faculties=[self.faculties[fid].name for fid in event.required_faculty_ids],
                    room_name=self.rooms[room_id].name if room_id else "TBD",
                    cohorts=[self.cohorts[cid].name for cid in event.required_cohort_ids]
                )
        return grid

    def project_room_grid(self, room_id: str, solved: Dict[str, Dict[str, Any]]) -> List[List[RenderCell]]:
        """
        Projects solved event instances into a room's 2D grid of shape (periods, days).
        """
        grid = [[RenderCell() for _ in range(self.days_per_week)] for _ in range(self.periods_per_day)]
        
        for inst_id in sorted(solved.keys()):
            assign = solved[inst_id]
            inst = self.instances[inst_id]
            event = self.events[inst.parent_event_id]
            
            if assign["room_id"] != room_id:
                continue
                
            start = assign["start_slot"]
            duration = inst.duration_periods
            
            for offset in range(duration):
                slot = start + offset
                day = slot // self.periods_per_day
                period = slot % self.periods_per_day
                
                grid[period][day] = RenderCell(
                    is_occupied=True,
                    subject_code=event.subject_code,
                    subject_name=event.name,
                    faculties=[self.faculties[fid].name for fid in event.required_faculty_ids],
                    room_name=self.rooms[room_id].name if room_id else "TBD",
                    cohorts=[self.cohorts[cid].name for cid in event.required_cohort_ids]
                )
        return grid
