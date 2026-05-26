from pydantic import BaseModel, Field, ConfigDict
from typing import List, Set, Optional, Dict, Any
from enum import Enum
from scheduler.domain_models.enums import SubjectPriority

class ResourceType(str, Enum):
    FACULTY = "FACULTY"
    STUDENT_COHORT = "STUDENT_COHORT"
    ROOM = "ROOM"

class SubjectType(str, Enum):
    THEORY = "THEORY"
    LAB = "LAB"

class RoomType(str, Enum):
    LECTURE_HALL = "LECTURE_HALL"
    LABORATORY = "LABORATORY"

class GraphBaseModel(BaseModel):
    model_config = ConfigDict(
        use_enum_values=True,
        validate_assignment=True,
        populate_by_name=True,
        frozen=True
    )

class ResourceNode(GraphBaseModel):
    id: str = Field(..., min_length=1)
    name: str = Field(..., min_length=1)
    type: ResourceType

class StudentCohortNode(ResourceNode):
    type: ResourceType = ResourceType.STUDENT_COHORT
    parent_section_id: Optional[str] = None
    size: int = Field(..., gt=0)

class FacultyNode(ResourceNode):
    type: ResourceType = ResourceType.FACULTY
    department: str = Field(..., min_length=1)
    max_daily_load: int = Field(..., gt=0, le=12)
    max_weekly_load: int = Field(..., gt=0, le=60)

class RoomNode(ResourceNode):
    type: ResourceType = ResourceType.ROOM
    room_type: RoomType
    capacity: int = Field(..., gt=0)
    equipment_tags: Set[str] = Field(default_factory=set)

class InstitutionalEventNode(GraphBaseModel):
    id: str = Field(..., min_length=1)
    subject_code: str = Field(..., min_length=1)
    name: str = Field(..., min_length=1)
    subject_type: SubjectType
    subject_priority: SubjectPriority = SubjectPriority.CORE
    required_faculty_ids: Set[str] = Field(..., min_length=1)
    required_cohort_ids: Set[str] = Field(..., min_length=1)
    required_room_type: RoomType
    duration_periods: int = Field(..., gt=0)
    weekly_frequency: int = Field(..., gt=0)

class EventInstanceNode(GraphBaseModel):
    id: str = Field(..., min_length=1)
    parent_event_id: str = Field(..., min_length=1)
    instance_index: int = Field(..., ge=0)
    duration_periods: int = Field(..., gt=0)
