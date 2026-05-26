import random
from typing import List, Tuple, Dict, Any
from scheduler.domain_models.enums import SubjectType, RoomType
from scheduler.domain_models.models import (
    Subject, Faculty, Room, Section, TimeSlot, AcademicCalendar,
    CohortGroup, SharedTeachingBlock, SynchronizationCluster, ElectiveGroup
)

def create_deterministic_calendar(days: int = 5, periods: int = 8, prefix: str = "CAL") -> AcademicCalendar:
    """Generates a standard academic calendar with slots."""
    slots = []
    slot_id = 0
    for d in range(days):
        for p in range(periods):
            # Mid-day slots get slightly lower energy scores, morning high energy
            energy = 100.0 if p < 4 else 50.0
            if p == 4: # Lunch slot
                energy = -100.0
            slots.append(TimeSlot(id=slot_id, day=d, period=p, energy_score=energy))
            slot_id += 1
    return AcademicCalendar(
        id=f"{prefix}-DEFAULT",
        name=f"Calendar {days}x{periods}",
        days_per_week=days,
        periods_per_day=periods,
        time_slots=slots
    )

def generate_micro_profile() -> Tuple[
    List[Subject], List[Faculty], List[Room], List[Section], AcademicCalendar,
    List[CohortGroup], List[SharedTeachingBlock], List[SynchronizationCluster], List[ElectiveGroup]
]:
    """
    Micro-Scale Profile:
    - 1 Section, 1 Room, 5 Subjects.
    - Calendar: 3 days, 4 periods = 12 slots.
    - Deterministic single-faculty math scheduling.
    """
    calendar = create_deterministic_calendar(days=3, periods=4, prefix="MICRO")
    
    faculties = [
        Faculty(id="FAC-SMITH", name="Dr. Smith", department="Math", max_daily_load=3, max_weekly_load=6)
    ]
    
    rooms = [
        Room(id="ROOM-LEC", name="Lecture 1", type=RoomType.LECTURE_HALL, capacity=40, building="Main")
    ]
    
    subjects = []
    for i in range(5):
        subjects.append(Subject(
            id=f"SUB-M{i}", code=f"SUB-M{i}", name=f"Math Subject {i}",
            type=SubjectType.THEORY, weekly_hours=1, contiguous_required=1,
            faculty_ids=["FAC-SMITH"]
        ))
        
    section = Section(
        id="SEC-A", name="Section A", student_count=30, core_subject_ids=[s.id for s in subjects]
    )
    
    return subjects, faculties, rooms, [section], calendar, [], [], [], []

def generate_mid_profile() -> Tuple[
    List[Subject], List[Faculty], List[Room], List[Section], AcademicCalendar,
    List[CohortGroup], List[SharedTeachingBlock], List[SynchronizationCluster], List[ElectiveGroup]
]:
    """
    Mid-Scale Profile:
    - 4 Sections, 3 Rooms, 4 Faculty, 20 Subjects.
    - Calendar: 3 days, 6 periods = 18 slots.
    - Includes 2 Joint synchronized subjects, 1 Lab block (duration 2).
    """
    calendar = create_deterministic_calendar(days=3, periods=6, prefix="MID")
    
    faculties = [
        Faculty(id="FAC-SMITH", name="Dr. Smith", department="Math", max_daily_load=4, max_weekly_load=12),
        Faculty(id="FAC-JONES", name="Dr. Jones", department="Physics", max_daily_load=4, max_weekly_load=12),
        Faculty(id="FAC-ALICE", name="Prof. Alice", department="CS", max_daily_load=4, max_weekly_load=12),
        Faculty(id="FAC-BOB", name="Prof. Bob", department="EE", max_daily_load=4, max_weekly_load=12)
    ]
    
    rooms = [
        Room(id="ROOM-LEC1", name="Lecture Hall 1", type=RoomType.LECTURE_HALL, capacity=40, building="Main"),
        Room(id="ROOM-LEC2", name="Lecture Hall 2", type=RoomType.LECTURE_HALL, capacity=40, building="Main"),
        Room(id="ROOM-LAB1", name="Computer Lab 1", type=RoomType.LABORATORY, capacity=40, building="Tech")
    ]
    
    subjects = [
        Subject(id="SUB-JMATH", code="SUB-JMATH", name="Joint Mathematics", type=SubjectType.JOINT, weekly_hours=2, contiguous_required=1, sync_group="J-MATH", faculty_ids=["FAC-SMITH"]),
        Subject(id="SUB-JPHYS", code="SUB-JPHYS", name="Joint Physics", type=SubjectType.JOINT, weekly_hours=2, contiguous_required=1, sync_group="J-PHYSICS", faculty_ids=["FAC-JONES"]),
        Subject(id="SUB-CSLAB", code="SUB-CSLAB", name="CS Lab", type=SubjectType.LAB, weekly_hours=2, contiguous_required=2, requires_lab=True, faculty_ids=["FAC-ALICE"])
    ]
    
    # 17 standard theory courses to pad sections
    for i in range(17):
        subjects.append(Subject(
            id=f"SUB-TH{i}", code=f"SUB-TH{i}", name=f"Theory {i}",
            type=SubjectType.THEORY, weekly_hours=1, contiguous_required=1,
            faculty_ids=["FAC-BOB"]
        ))
        
    sections = [
        Section(id="SEC-A", name="Section A", student_count=30, core_subject_ids=["SUB-JMATH", "SUB-JPHYS", "SUB-CSLAB", "SUB-TH0", "SUB-TH1"]),
        Section(id="SEC-B", name="Section B", student_count=30, core_subject_ids=["SUB-JMATH", "SUB-JPHYS", "SUB-TH2", "SUB-TH3", "SUB-TH4"]),
        Section(id="SEC-C", name="Section C", student_count=30, core_subject_ids=["SUB-TH5", "SUB-TH6", "SUB-TH7", "SUB-TH8", "SUB-TH9"]),
        Section(id="SEC-D", name="Section D", student_count=30, core_subject_ids=["SUB-TH10", "SUB-TH11", "SUB-TH12", "SUB-TH13", "SUB-TH14"])
    ]
    
    return subjects, faculties, rooms, sections, calendar, [], [], [], []

def generate_institutional_profile() -> Tuple[
    List[Subject], List[Faculty], List[Room], List[Section], AcademicCalendar,
    List[CohortGroup], List[SharedTeachingBlock], List[SynchronizationCluster], List[ElectiveGroup]
]:
    """
    Institutional-Scale Profile:
    - 15 Sections, 10 Rooms, 15 Faculty, 120+ session requirements.
    - Calendar: 3 days, 6 periods = 18 slots.
    - Heavily saturated, represents tight space contention.
    """
    calendar = create_deterministic_calendar(days=3, periods=6, prefix="INST")
    
    faculties = []
    for f in range(15):
        faculties.append(Faculty(
            id=f"FAC-{f}", name=f"Faculty {f}", department="Engineering",
            max_daily_load=4, max_weekly_load=16
        ))
        
    rooms = []
    for r in range(8):
        rooms.append(Room(id=f"ROOM-LEC{r}", name=f"Lecture {r}", type=RoomType.LECTURE_HALL, capacity=40, building="Main"))
    for r in range(2):
        rooms.append(Room(id=f"ROOM-LAB{r}", name=f"Laboratory {r}", type=RoomType.LABORATORY, capacity=40, building="Tech"))
        
    subjects = [
        Subject(id="SUB-JSYNC1", code="SUB-JSYNC1", name="Joint Core 1", type=SubjectType.JOINT, weekly_hours=2, contiguous_required=1, sync_group="J-CORE1", faculty_ids=["FAC-0"]),
        Subject(id="SUB-JSYNC2", code="SUB-JSYNC2", name="Joint Core 2", type=SubjectType.JOINT, weekly_hours=2, contiguous_required=1, sync_group="J-CORE2", faculty_ids=["FAC-1"]),
        Subject(id="SUB-LAB1", code="SUB-LAB1", name="Engineering Lab 1", type=SubjectType.LAB, weekly_hours=2, contiguous_required=2, requires_lab=True, faculty_ids=["FAC-2"]),
        Subject(id="SUB-LAB2", code="SUB-LAB2", name="Engineering Lab 2", type=SubjectType.LAB, weekly_hours=2, contiguous_required=2, requires_lab=True, faculty_ids=["FAC-3"])
    ]
    
    # 100 Theory Subjects
    for i in range(100):
        qualified_fac = f"FAC-{i % 15}"
        subjects.append(Subject(
            id=f"SUB-TH{i}", code=f"SUB-TH{i}", name=f"Theory {i}",
            type=SubjectType.THEORY, weekly_hours=1, contiguous_required=1,
            faculty_ids=[qualified_fac]
        ))
        
    sections = []
    for s in range(15):
        sub_list = ["SUB-JSYNC1", "SUB-JSYNC2"]
        if s % 2 == 0:
            sub_list.append("SUB-LAB1")
        else:
            sub_list.append("SUB-LAB2")
            
        for idx in range(5):
            sub_idx = (s * 5 + idx) % 100
            sub_list.append(f"SUB-TH{sub_idx}")
            
        sections.append(Section(
            id=f"SEC-{s}", name=f"Section {s}", student_count=30, core_subject_ids=sub_list
        ))
        
    return subjects, faculties, rooms, sections, calendar, [], [], [], []

def generate_enterprise_profile() -> Tuple[
    List[Subject], List[Faculty], List[Room], List[Section], AcademicCalendar,
    List[CohortGroup], List[SharedTeachingBlock], List[SynchronizationCluster], List[ElectiveGroup]
]:
    """
    Enterprise-Scale Profile:
    - 30 Sections, 20 Rooms, 30 Faculty, 240+ session requirements.
    - Calendar: 5 days, 8 periods = 40 slots.
    - Large shared cohort groups & complex elective placeholder scheduling.
    """
    calendar = create_deterministic_calendar(days=5, periods=8, prefix="ENT")
    
    faculties = []
    for f in range(30):
        # We also assign unavailable windows deterministically (e.g. Wednesday afternoons off)
        unavail = []
        if f % 3 == 0:
            from scheduler.domain_models.models import TimeWindow
            unavail.append(TimeWindow(day=2, start_period=4, end_period=7))
        faculties.append(Faculty(
            id=f"FAC-{f}", name=f"Faculty {f}", department="Computer Science",
            max_daily_load=5, max_weekly_load=20, unavailable_windows=unavail
        ))
        
    rooms = []
    for r in range(16):
        rooms.append(Room(id=f"ROOM-LEC{r}", name=f"Lecture Hall {r}", type=RoomType.LECTURE_HALL, capacity=50, building="Block A" if r < 8 else "Block B"))
    for r in range(4):
        rooms.append(Room(id=f"ROOM-LAB{r}", name=f"Science Lab {r}", type=RoomType.LABORATORY, capacity=40, building="Tech Centre"))
        
    subjects = []
    # Deterministic Elective groups (French vs German vs Japanese)
    elective_subs = [
        Subject(id="FR101", code="FR101", name="French Language", type=SubjectType.ELECTIVE, weekly_hours=2, contiguous_required=1, faculty_ids=["FAC-0"]),
        Subject(id="GER101", code="GER101", name="German Language", type=SubjectType.ELECTIVE, weekly_hours=2, contiguous_required=1, faculty_ids=["FAC-1"]),
        Subject(id="JAP101", code="JAP101", name="Japanese Language", type=SubjectType.ELECTIVE, weekly_hours=2, contiguous_required=1, faculty_ids=["FAC-2"])
    ]
    subjects.extend(elective_subs)
    
    eg_lang = ElectiveGroup(
        id="LANG-GROUP",
        name="Language Elective Group",
        subject_ids=["FR101", "GER101", "JAP101"],
        weekly_hours=2,
        contiguous_required=1
    )
    
    # 200 standard courses
    for i in range(200):
        qualified_fac = f"FAC-{i % 30}"
        subjects.append(Subject(
            id=f"SUB-TH{i}", code=f"SUB-TH{i}", name=f"Enterprise Theory {i}",
            type=SubjectType.THEORY, weekly_hours=1, contiguous_required=1,
            faculty_ids=[qualified_fac]
        ))
        
    # Shared Cohort definitions
    cohorts = [
        CohortGroup(id="CG-YEAR1", name="CSE Year 1 Cohort", section_ids=["SEC-0", "SEC-1", "SEC-2", "SEC-3"])
    ]
    
    subjects.append(Subject(
        id="SUB-SHARED1", code="SUB-SHARED1", name="Orientation Lecture",
        type=SubjectType.THEORY, weekly_hours=2, contiguous_required=1,
        faculty_ids=["FAC-3"]
    ))
    
    shared_blocks = [
        SharedTeachingBlock(
            id="SB-ORIENT",
            cohort_group_id="CG-YEAR1",
            subject_id="SUB-SHARED1",
            faculty_ids=["FAC-3"],
            weekly_hours=2,
            contiguous_required=1
        )
    ]
    
    sections = []
    for s in range(30):
        sub_list = []
        if s < 4:
            sub_list.append("SUB-SHARED1")
        # Every section gets the elective language block
        sub_list.append("FR101")
        sub_list.append("GER101")
        sub_list.append("JAP101")
        
        for idx in range(6):
            sub_idx = (s * 6 + idx) % 200
            sub_list.append(f"SUB-TH{sub_idx}")
            
        sections.append(Section(
            id=f"SEC-{s}", name=f"Section {s}", student_count=35, core_subject_ids=sub_list
        ))
        
    return subjects, faculties, rooms, sections, calendar, cohorts, shared_blocks, [], [eg_lang]
