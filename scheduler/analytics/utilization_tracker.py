from typing import Dict, List, Tuple, Any
from ortools.sat.python import cp_model
from scheduler.domain_models.models import Room, Section, AcademicCalendar

class UtilizationTracker:
    """
    Analyzes physical room assets. Tracks spatial seat utilization ratios 
    and temporal room hours utilization across the scheduling timeline.
    """
    def __init__(
        self,
        solver: cp_model.CpSolver,
        registry: Dict[str, Any],
        calendar: AcademicCalendar,
        rooms: List[Room],
        sections: List[Section]
    ):
        self.solver = solver
        self.registry = registry
        self.calendar = calendar
        self.rooms = rooms
        self.sections = sections
        
        self.rooms_dict = {r.id: r for r in rooms}
        self.sections_dict = {s.id: s for s in sections}

    def collect_all(self) -> Dict[str, Any]:
        """Calculates both spatial and temporal utilization metrics."""
        has_solution = self.solver.ResponseProto().status in [cp_model.OPTIMAL, cp_model.FEASIBLE]
        
        if not has_solution:
            return {
                "average_spatial_utilization": 0.0,
                "average_temporal_utilization": 0.0,
                "room_reports": {}
            }

        # 1. Compile room occupancy maps
        # room_occupancy_grid: room_id -> timeslot_id -> list of section_ids
        room_occupancy_grid: Dict[str, Dict[int, List[str]]] = {r.id: {} for r in self.rooms}
        
        rooms_vars = self.registry.get("rooms", {})
        intervals = self.registry.get("intervals", {})

        for key, var in rooms_vars.items():
            if self.solver.Value(var) == 1:
                section_id, subject_id, block_idx, room_id = key
                
                # Fetch starting and ending timeslots of the block
                block = intervals[section_id][subject_id][block_idx]
                start_slot = int(self.solver.Value(block["start"]))
                end_slot = int(self.solver.Value(block["end"]))
                
                for t in range(start_slot, end_slot):
                    if t not in room_occupancy_grid[room_id]:
                        room_occupancy_grid[room_id][t] = []
                    if section_id not in room_occupancy_grid[room_id][t]:
                        room_occupancy_grid[room_id][t].append(section_id)

        # 2. Compute spatial and temporal metrics per room
        room_reports = {}
        total_spatial_efficiency_sum = 0.0
        total_spatial_efficiency_count = 0
        
        total_slots = len(self.calendar.time_slots)

        for room in self.rooms:
            room_grid = room_occupancy_grid[room.id]
            
            # Temporal busy hours
            occupied_slots_count = len(room_grid)
            temporal_utilization = occupied_slots_count / total_slots if total_slots > 0 else 0.0

            # Spatial seat efficiency
            spatial_efficiencies = []
            for t, sec_list in room_grid.items():
                students = sum(self.sections_dict[sec_id].student_count for sec_id in sec_list)
                efficiency = students / room.capacity if room.capacity > 0 else 0.0
                spatial_efficiencies.append(efficiency)
                
                total_spatial_efficiency_sum += efficiency
                total_spatial_efficiency_count += 1

            avg_spatial = sum(spatial_efficiencies) / len(spatial_efficiencies) if spatial_efficiencies else 0.0

            room_reports[room.id] = {
                "name": room.name,
                "type": room.type,
                "capacity": room.capacity,
                "temporal_utilization": temporal_utilization,
                "average_spatial_utilization": avg_spatial,
                "occupied_hours": occupied_slots_count
            }

        global_avg_spatial = (
            total_spatial_efficiency_sum / total_spatial_efficiency_count 
            if total_spatial_efficiency_count > 0 
            else 0.0
        )
        
        global_avg_temporal = (
            sum(r["temporal_utilization"] for r in room_reports.values()) / len(self.rooms)
            if self.rooms
            else 0.0
        )

        return {
            "average_spatial_utilization": global_avg_spatial,
            "average_temporal_utilization": global_avg_temporal,
            "room_reports": room_reports
        }
