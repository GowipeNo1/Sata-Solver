from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional, Dict

class SubjectType(Enum):
    THEORY = "T"
    PRACTICAL = "P"
    JOINT = "J"

class SubjectPriority(Enum):
    CORE = 1
    ELECTIVE = 2
    VAC = 3
    NSS = 4
    CC = 5

class RoomType(Enum):
    LECTURE = "LECTURE"
    LAB = "LAB"
    WORKSHOP = "WORKSHOP"

@dataclass
class TimeWindow:
    day: int
    start_period: int
    end_period: int

@dataclass
class TimeSlot:
    id: int
    day: int
    period: int
    energy_score: float

@dataclass
class Subject:
    id: str
    code: str
    name: str
    type: SubjectType
    faculty_ids: List[str]
    weekly_hours: int
    contiguous_required: int
    synchronization_group: Optional[str]
    energy_weight: float
    priority: SubjectPriority
    requires_lab: bool
    allowed_rooms: List[str]

@dataclass
class Faculty:
    id: str
    name: str
    department: str
    availability_windows: List[TimeWindow]
    max_daily_load: int
    max_weekly_load: int

@dataclass
class Room:
    id: str
    type: RoomType
    capacity: int
    building: str

@dataclass
class Section:
    id: str
    batch_id: str
    student_count: int
    subject_requirements: List[Subject]

@dataclass
class ScheduleBlock:
    """Represents a scheduled block in the final timetable."""
    subject_id: str
    faculty_ids: List[str]
    room_id: str
    section_id: str
    time_slot_ids: List[int]
