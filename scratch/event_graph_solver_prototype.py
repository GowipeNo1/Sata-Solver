import time
from typing import List, Set, Dict, Any, Tuple, Optional
from enum import Enum
from pydantic import BaseModel, Field, model_validator
from ortools.sat.python import cp_model

# ==============================================================================
# 1. DOMAIN MODELS & GRAPH DEFINITIONS
# ==============================================================================

class RoomType(str, Enum):
    LECTURE_HALL = "LECTURE_HALL"
    LABORATORY = "LABORATORY"

class SubjectType(str, Enum):
    THEORY = "THEORY"
    LAB = "LAB"

class ResourceType(str, Enum):
    FACULTY = "FACULTY"
    STUDENT_COHORT = "STUDENT_COHORT"
    ROOM = "ROOM"

class TimeSlot(BaseModel):
    id: int
    day: int
    period: int

class StudentCohort(BaseModel):
    id: str
    name: str
    size: int

class Faculty(BaseModel):
    id: str
    name: str
    max_daily_load: int = 4
    max_weekly_load: int = 12

class Room(BaseModel):
    id: str
    name: str
    type: RoomType
    capacity: int

class InstitutionalEvent(BaseModel):
    id: str
    subject_code: str
    subject_name: str
    subject_type: SubjectType
    faculty_ids: List[str]
    cohort_ids: List[str]  # Bipartite projection mapping to participating cohorts
    required_room_type: RoomType = RoomType.LECTURE_HALL
    duration_periods: int = 1
    weekly_frequency: int = 3
    contiguous_required: int = 1

class EventInstance(BaseModel):
    id: str
    parent_event_id: str
    instance_index: int
    duration: int

# ==============================================================================
# 2. SOLVER LAYER: VARIABLE REGISTRY & GRAPH BUILDER
# ==============================================================================

class CPVarRegistry:
    def __init__(self):
        # event_instance_id -> {"start": IntVar, "end": IntVar, "interval": IntervalVar, "presence": BoolVar}
        self.event_vars: Dict[str, Dict[str, Any]] = {}
        # (event_instance_id, room_id) -> BoolVar
        self.room_allocations: Dict[Tuple[str, str], cp_model.BoolVar] = {}
        # (resource_type, resource_id, timeslot_id) -> List[BoolVar]
        self.occupancy_grid: Dict[Tuple[ResourceType, str, int], List[cp_model.BoolVar]] = {}

class EventGraphSolver:
    def __init__(
        self,
        cohorts: List[StudentCohort],
        faculties: List[Faculty],
        rooms: List[Room],
        events: List[InstitutionalEvent],
        timeslots: List[TimeSlot],
        periods_per_day: int = 4,
        days_per_week: int = 5
    ):
        self.cohorts = cohorts
        self.faculties = faculties
        self.rooms = rooms
        self.events = events
        self.timeslots = timeslots
        self.periods_per_day = periods_per_day
        self.days_per_week = days_per_week
        
        self.model = cp_model.CpModel()
        self.registry = CPVarRegistry()
        self.instances: List[EventInstance] = []
        
        # Build instances list from events
        for event in self.events:
            for idx in range(event.weekly_frequency):
                inst_id = f"inst_{event.id}_occ_{idx}"
                self.instances.append(
                    EventInstance(
                        id=inst_id,
                        parent_event_id=event.id,
                        instance_index=idx,
                        duration=event.duration_periods
                    )
                )

    def build_variables(self):
        """
        Creates single CP-SAT IntervalVars per EventInstance and projects them
        onto the resource occupancy grid.
        """
        max_slot = len(self.timeslots)
        events_dict = {e.id: e for e in self.events}
        
        for inst in self.instances:
            event = events_dict[inst.parent_event_id]
            
            # 1. Create Temporal Variables for the Instance
            presence_var = self.model.NewBoolVar(f"presence_{inst.id}")
            start_var = self.model.NewIntVar(0, max_slot - inst.duration, f"start_{inst.id}")
            end_var = self.model.NewIntVar(inst.duration, max_slot, f"end_{inst.id}")
            interval_var = self.model.NewOptionalIntervalVar(
                start_var, inst.duration, end_var, presence_var, f"interval_{inst.id}"
            )
            
            self.registry.event_vars[inst.id] = {
                "start": start_var,
                "end": end_var,
                "interval": interval_var,
                "presence": presence_var
            }
            
            # 2. Setup Room Choice Allocation variables
            allowed_rooms = [r for r in self.rooms if r.type == event.required_room_type]
            room_vars = {}
            for room in allowed_rooms:
                room_active = self.model.NewBoolVar(f"room_{room.id}_for_{inst.id}")
                self.registry.room_allocations[(inst.id, room.id)] = room_active
                room_vars[room.id] = room_active
                
                # Project occupancy onto the ROOM resource
                self._project_occupancy_to_resource(
                    inst, room_active, start_var, end_var, ResourceType.ROOM, room.id
                )
                
            # If the event is present, exactly one suitable room must be allocated
            self.model.Add(sum(room_vars.values()) == 1).OnlyEnforceIf(presence_var)
            # If event is absent, no rooms are allocated
            self.model.Add(sum(room_vars.values()) == 0).OnlyEnforceIf(presence_var.Not())

            # 3. Project occupancy onto FACULTY and COHORT resources
            for f_id in event.faculty_ids:
                self._project_occupancy_to_resource(
                    inst, presence_var, start_var, end_var, ResourceType.FACULTY, f_id
                )
                
            for c_id in event.cohort_ids:
                self._project_occupancy_to_resource(
                    inst, presence_var, start_var, end_var, ResourceType.STUDENT_COHORT, c_id
                )

    def _project_occupancy_to_resource(
        self,
        inst: EventInstance,
        presence_var: cp_model.BoolVar,
        start_var: cp_model.IntVar,
        end_var: cp_model.IntVar,
        res_type: ResourceType,
        res_id: str
    ):
        """
        Channels temporal intervals to timeslot occupancy variables on a specific resource.
        """
        for ts in self.timeslots:
            t = ts.id
            active_var = self.model.NewBoolVar(f"active_{inst.id}_{res_type.value}_{res_id}_at_{t}")
            
            # Channeling implications
            self.model.AddImplication(active_var, presence_var)
            self.model.Add(start_var <= t).OnlyEnforceIf(active_var)
            self.model.Add(end_var > t).OnlyEnforceIf(active_var)
            
            # Inverse conditions
            slot_before = self.model.NewBoolVar(f"before_{inst.id}_{t}")
            slot_after = self.model.NewBoolVar(f"after_{inst.id}_{t}")
            self.model.Add(start_var > t).OnlyEnforceIf(slot_before)
            self.model.Add(end_var <= t).OnlyEnforceIf(slot_after)
            self.model.Add(slot_before + slot_after >= 1).OnlyEnforceIf([presence_var, active_var.Not()])
            
            # Register in occupancy grid
            grid_key = (res_type, res_id, t)
            if grid_key not in self.registry.occupancy_grid:
                self.registry.occupancy_grid[grid_key] = []
            self.registry.occupancy_grid[grid_key].append(active_var)

    def apply_constraints(self):
        """
        Applies graph-wide constraints: resource collision avoidance and day-spreading.
        """
        # 1. Resource Collision Avoidance (Mutually exclusive occupancy)
        for (res_type, res_id, t), active_list in self.registry.occupancy_grid.items():
            self.model.Add(sum(active_list) <= 1)
            
        # 2. Spreading: Ensure occurrences of the same subject do not happen on the same day
        events_dict = {e.id: e for e in self.events}
        for event in self.events:
            insts_for_evt = [i for i in self.instances if i.parent_event_id == event.id]
            if len(insts_for_evt) <= 1:
                continue
                
            # For each instance, calculate day variable: day = start // periods_per_day
            day_vars = []
            for inst in insts_for_evt:
                vars_dict = self.registry.event_vars[inst.id]
                day_var = self.model.NewIntVar(0, self.days_per_week - 1, f"day_{inst.id}")
                self.model.AddDivisionEquality(day_var, vars_dict["start"], self.periods_per_day)
                day_vars.append(day_var)
                
            # All occurrences of this event must fall on different days
            self.model.AddAllDifferent(day_vars)
            
        # 3. Force all occurrences to be present
        for inst in self.instances:
            self.model.Add(self.registry.event_vars[inst.id]["presence"] == 1)

    def solve(self) -> Optional[Dict[str, Any]]:
        """
        Runs the CP-SAT solver and compiles assignments.
        """
        solver = cp_model.CpSolver()
        solver.parameters.max_time_in_seconds = 5.0
        status = solver.Solve(self.model)
        
        if status not in [cp_model.OPTIMAL, cp_model.FEASIBLE]:
            return None
            
        solved_assignments = {}
        events_dict = {e.id: e for e in self.events}
        
        for inst in self.instances:
            vars_dict = self.registry.event_vars[inst.id]
            start_val = solver.Value(vars_dict["start"])
            end_val = solver.Value(vars_dict["end"])
            
            # Find assigned room
            assigned_room = ""
            allowed_rooms = [r for r in self.rooms if r.type == events_dict[inst.parent_event_id].required_room_type]
            for room in allowed_rooms:
                room_active = self.registry.room_allocations[(inst.id, room.id)]
                if solver.Value(room_active) == 1:
                    assigned_room = room.id
                    break
                    
            solved_assignments[inst.id] = {
                "start_slot": start_val,
                "end_slot": end_val,
                "room_id": assigned_room
            }
            
        return solved_assignments

# ==============================================================================
# 3. RENDERING LAYOUT ENGINE (PROJECTION)
# ==============================================================================

class GridCell(BaseModel):
    cell_type: str
    subject_code: str = ""
    subject_name: str = ""
    faculties: List[str] = []
    room_name: str = ""
    cohorts: List[str] = []

class ProjectionRenderer:
    def __init__(
        self,
        events: List[InstitutionalEvent],
        instances: List[EventInstance],
        cohorts: List[StudentCohort],
        faculties: List[Faculty],
        rooms: List[Room],
        periods_per_day: int,
        days_per_week: int
    ):
        self.events_dict = {e.id: e for e in events}
        self.instances_dict = {inst.id: inst for inst in instances}
        self.cohorts_dict = {c.id: c for c in cohorts}
        self.faculties_dict = {f.id: f for f in faculties}
        self.rooms_dict = {r.id: r for r in rooms}
        self.periods_per_day = periods_per_day
        self.days_per_week = days_per_week

    def project_cohort_grid(self, cohort_id: str, solved: Dict[str, Any]) -> List[List[GridCell]]:
        """
        Projects graph solution onto a specific Cohort's 2D timetable.
        """
        grid = [[GridCell(cell_type="FREE") for _ in range(self.days_per_week)] 
                for _ in range(self.periods_per_day)]
        
        for inst_id, assign in solved.items():
            inst = self.instances_dict[inst_id]
            event = self.events_dict[inst.parent_event_id]
            
            if cohort_id not in event.cohort_ids:
                continue
                
            start = assign["start_slot"]
            for offset in range(inst.duration):
                slot = start + offset
                day = slot // self.periods_per_day
                period = slot % self.periods_per_day
                
                grid[period][day] = GridCell(
                    cell_type="LECTURE" if event.subject_type == SubjectType.THEORY else "LAB",
                    subject_code=event.subject_code,
                    subject_name=event.subject_name,
                    faculties=[self.faculties_dict[fid].name for fid in event.faculty_ids],
                    room_name=self.rooms_dict[assign["room_id"]].name if assign["room_id"] else "TBD",
                    cohorts=[self.cohorts_dict[cid].name for cid in event.cohort_ids]
                )
        return grid

    def project_faculty_grid(self, faculty_id: str, solved: Dict[str, Any]) -> List[List[GridCell]]:
        """
        Projects graph solution onto a specific Faculty member's 2D timetable.
        """
        grid = [[GridCell(cell_type="FREE") for _ in range(self.days_per_week)] 
                for _ in range(self.periods_per_day)]
        
        for inst_id, assign in solved.items():
            inst = self.instances_dict[inst_id]
            event = self.events_dict[inst.parent_event_id]
            
            if faculty_id not in event.faculty_ids:
                continue
                
            start = assign["start_slot"]
            for offset in range(inst.duration):
                slot = start + offset
                day = slot // self.periods_per_day
                period = slot % self.periods_per_day
                
                grid[period][day] = GridCell(
                    cell_type="LECTURE" if event.subject_type == SubjectType.THEORY else "LAB",
                    subject_code=event.subject_code,
                    subject_name=event.subject_name,
                    faculties=[self.faculties_dict[fid].name for fid in event.faculty_ids],
                    room_name=self.rooms_dict[assign["room_id"]].name if assign["room_id"] else "TBD",
                    cohorts=[self.cohorts_dict[cid].name for cid in event.cohort_ids]
                )
        return grid

# ==============================================================================
# 4. EXECUTION AND VALIDATION RUNNER
# ==============================================================================

def run_prototype():
    print("=" * 80)
    print("           INSTITUTIONAL EVENT GRAPH THEORY: PROTOVAL RUNNER")
    print("=" * 80 + "\n")

    # Setup Calendar structure: 5 days, 4 periods/day = 20 slots
    periods = 4
    days = 5
    timeslots = [TimeSlot(id=i, day=i // periods, period=i % periods) for i in range(days * periods)]

    # Define Cohorts (Sections)
    cohorts = [
        StudentCohort(id="cse_aiml_a", name="I CSE AIML A", size=60),
        StudentCohort(id="cse_aiml_b", name="I CSE AIML B", size=60),
        StudentCohort(id="cse_ai", name="I CSE AI", size=55),
        StudentCohort(id="cse_bda", name="I CSE BDA", size=50),
    ]

    # Define Faculty
    faculties = [
        Faculty(id="f_kannan", name="Dr. S. Kannan"),
        Faculty(id="f_jessy", name="Dr. G. Jessy Sujana"),
        Faculty(id="f_vishnu", name="Ms. A. Vishnupriya")
    ]

    # Define Rooms
    rooms = [
        Room(id="r_lh1", name="Lecture Hall 1", type=RoomType.LECTURE_HALL, capacity=120),
        Room(id="r_lh2", name="Lecture Hall 2", type=RoomType.LECTURE_HALL, capacity=120),
        Room(id="r_lab1", name="Computing Laboratory 1", type=RoomType.LABORATORY, capacity=60)
    ]

    # Define Events (including the shared teaching event across 4 cohorts)
    events = [
        # Shared Event: CSE 1001 taught by Kannan to ALL 4 cohorts simultaneously in a Lecture Hall
        InstitutionalEvent(
            id="shared_pps",
            subject_code="26CSE1001J",
            subject_name="Programming for Problem Solving",
            subject_type=SubjectType.THEORY,
            faculty_ids=["f_kannan"],
            cohort_ids=["cse_aiml_a", "cse_aiml_b", "cse_ai", "cse_bda"],
            required_room_type=RoomType.LECTURE_HALL,
            duration_periods=1,
            weekly_frequency=3
        ),
        # Distinct Section Events: Math 101 taught to Section A by Jessy
        InstitutionalEvent(
            id="aiml_a_math",
            subject_code="MATE101",
            subject_name="Engineering Mathematics",
            subject_type=SubjectType.THEORY,
            faculty_ids=["f_jessy"],
            cohort_ids=["cse_aiml_a"],
            required_room_type=RoomType.LECTURE_HALL,
            duration_periods=1,
            weekly_frequency=3
        ),
        # Distinct Section Events: Physics taught to Section B by Vishnupriya
        InstitutionalEvent(
            id="aiml_b_phy",
            subject_code="PHY101",
            subject_name="Engineering Physics",
            subject_type=SubjectType.THEORY,
            faculty_ids=["f_vishnu"],
            cohort_ids=["cse_aiml_b"],
            required_room_type=RoomType.LECTURE_HALL,
            duration_periods=1,
            weekly_frequency=3
        )
    ]

    # 1. Initialize Solver
    print("[1/4] Constructing Event Graph and Variables...")
    solver_engine = EventGraphSolver(cohorts, faculties, rooms, events, timeslots, periods, days)
    solver_engine.build_variables()
    
    # 2. Apply constraints
    print("[2/4] Injecting Graph-Based Propagation Constraints...")
    solver_engine.apply_constraints()
    
    # 3. Solve
    print("[3/4] Invoking CP-SAT Engine...")
    start_time = time.time()
    solved_assignments = solver_engine.solve()
    solve_duration = time.time() - start_time
    
    if not solved_assignments:
        print("[ERROR] Timetable generation failed: system is structurally UNSAT.")
        return

    print(f"[SUCCESS] Solver completed in {solve_duration:.4f} seconds.")
    print(f"Total scheduled event instances: {len(solved_assignments)}")

    # 4. Render and Verify Views
    print("\n[4/4] Executing Timetable Views Projection Renderer...")
    renderer = ProjectionRenderer(
        events, solver_engine.instances, cohorts, faculties, rooms, periods, days
    )
    
    # Verify exact synchronization: CSE 1001 J must fall at the same slot for AIML A, AIML B, AI, and BDA
    grid_aiml_a = renderer.project_cohort_grid("cse_aiml_a", solved_assignments)
    grid_aiml_b = renderer.project_cohort_grid("cse_aiml_b", solved_assignments)
    grid_ai = renderer.project_cohort_grid("cse_ai", solved_assignments)
    grid_bda = renderer.project_cohort_grid("cse_bda", solved_assignments)

    # Let's verify synchronization by scanning grids
    shared_pps_slots = []
    for day in range(days):
        for period in range(periods):
            cell_a = grid_aiml_a[period][day]
            if cell_a.subject_code == "26CSE1001J":
                shared_pps_slots.append((day, period))
                
                # Check synchronization across all grids
                cell_b = grid_aiml_b[period][day]
                cell_ai = grid_ai[period][day]
                cell_bda = grid_bda[period][day]
                
                assert cell_b.subject_code == "26CSE1001J", "AIML B not synchronized!"
                assert cell_ai.subject_code == "26CSE1001J", "AI not synchronized!"
                assert cell_bda.subject_code == "26CSE1001J", "BDA not synchronized!"
                
                # Check room selection is exactly identical
                assert cell_a.room_name == cell_b.room_name == cell_ai.room_name == cell_bda.room_name, "Rooms differ!"
                # Check faculty is identical
                assert cell_a.faculties == cell_b.faculties == cell_ai.faculties == cell_bda.faculties, "Faculties differ!"

    print("\n>>> SANITY CHECK PASSED: Dynamic Multi-View Projection verified!")
    print(f"Programming for Problem Solving (J-code) scheduled at slots: {shared_pps_slots}")
    print("Shared cohorts are 100% synchronized in Time, Room and Faculty views.\n")

    # Draw HTML/ASCII grid snippet for I CSE AIML A
    print("I CSE AIML A TIMETABLE:")
    print("-" * 75)
    days_labels = ["MON", "TUE", "WED", "THU", "FRI"]
    print("Period | " + " | ".join(f"{day:<11}" for day in days_labels))
    print("-" * 75)
    for period in range(periods):
        row_str = f"  P{period+1}   | "
        cells = []
        for day in range(days):
            cell = grid_aiml_a[period][day]
            if cell.cell_type == "FREE":
                cells.append(f"{'FREE':<11}")
            else:
                cells.append(f"{cell.subject_code:<11}")
        row_str += " | ".join(cells)
        print(row_str)
    print("-" * 75)

if __name__ == "__main__":
    run_prototype()
