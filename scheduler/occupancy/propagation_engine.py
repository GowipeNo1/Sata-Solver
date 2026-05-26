from typing import List, Dict, Any, Tuple
from ortools.sat.python import cp_model
from scheduler.domain_models.canonical_ontology import InstitutionalEvent
from scheduler.occupancy.canonical_event_occupancy import CanonicalEventOccupancy
from scheduler.occupancy.section_projection_occupancy import SectionProjectionOccupancy
from scheduler.occupancy.faculty_projection_occupancy import FacultyProjectionOccupancy
from scheduler.occupancy.room_projection_occupancy import RoomProjectionOccupancy

class OccupancyPropagationEngine:
    """
    Orchestrator engine managing the mapping and validation of CP-SAT interval variables
    to resource projection schedules.
    """
    def __init__(self, model: cp_model.CpModel, timeslots: List[int]):
        self.model = model
        self.timeslots = timeslots
        
        # Resource timelines
        self.cohorts: Dict[str, SectionProjectionOccupancy] = {}
        self.faculties: Dict[str, FacultyProjectionOccupancy] = {}
        self.rooms: Dict[str, RoomProjectionOccupancy] = {}

    def register_cohort(self, cohort_id: str):
        if cohort_id not in self.cohorts:
            self.cohorts[cohort_id] = SectionProjectionOccupancy(cohort_id, self.timeslots)

    def register_faculty(self, faculty_id: str):
        if faculty_id not in self.faculties:
            self.faculties[faculty_id] = FacultyProjectionOccupancy(faculty_id, self.timeslots)

    def register_room(self, room_id: str):
        if room_id not in self.rooms:
            self.rooms[room_id] = RoomProjectionOccupancy(room_id, self.timeslots)

    def propagate_event_occupancy(
        self,
        instance_id: str,
        event: InstitutionalEvent,
        presence_var: Any,
        start_var: cp_model.IntVar,
        end_var: cp_model.IntVar,
        allocated_room_vars: Dict[str, Any]
    ):
        """
        Builds the canonical temporal active state variables for an event instance,
        channels them to the interval endpoints, and propagates projections to resources.
        """
        # 1. Create canonical occupancy
        evt_occ = CanonicalEventOccupancy(instance_id, self.timeslots, self.model)
        evt_occ.channel_interval(presence_var, start_var, end_var)

        # 2. Project onto Cohorts
        for sec_proj in event.projections.section_projections:
            self.register_cohort(sec_proj.cohort_id)
            cohort_timeline = self.cohorts[sec_proj.cohort_id]
            for t in self.timeslots:
                cohort_timeline.register_event_occupancy(t, evt_occ.active_vars[t])

        # 3. Project onto Faculty
        for fac_proj in event.projections.faculty_projections:
            self.register_faculty(fac_proj.faculty_id)
            faculty_timeline = self.faculties[fac_proj.faculty_id]
            for t in self.timeslots:
                faculty_timeline.register_event_occupancy(t, evt_occ.active_vars[t])

        # 4. Project onto Rooms (Conditional on room allocation variables)
        for room_id, allocation_var in allocated_room_vars.items():
            self.register_room(room_id)
            room_timeline = self.rooms[room_id]
            
            for t in self.timeslots:
                # Room timeslot is active if and only if: event is active at slot t AND room is allocated
                room_active_at_t = self.model.NewBoolVar(f"room_{room_id}_active_for_{instance_id}_at_{t}")
                
                # Channeling: active and allocated => room_active_at_t
                self.model.Add(room_active_at_t == 1).OnlyEnforceIf([evt_occ.active_vars[t], allocation_var])
                self.model.Add(room_active_at_t == 0).OnlyEnforceIf(evt_occ.active_vars[t].Not())
                self.model.Add(room_active_at_t == 0).OnlyEnforceIf(allocation_var.Not())
                
                room_timeline.register_event_occupancy(t, room_active_at_t)

    def enforce_propagation_constraints(self):
        """
        Enforces collision checks across all resource grids.
        """
        for cohort in self.cohorts.values():
            cohort.enforce_conflict_prevention(self.model)

        for faculty in self.faculties.values():
            faculty.enforce_conflict_prevention(self.model)

        for room in self.rooms.values():
            room.enforce_conflict_prevention(self.model)
        
        print("[Occupancy Propagation Engine]: Exclusivity constraints enforced successfully.")
