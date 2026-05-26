from enum import Enum

class SubjectType(str, Enum):
    THEORY = "THEORY"
    LAB = "LAB"
    JOINT = "JOINT"
    ELECTIVE = "ELECTIVE"
    VALUE_ADDED = "VALUE_ADDED"

class SubjectPriority(str, Enum):
    CORE = "CORE"
    ELECTIVE = "ELECTIVE"
    VAC = "VALUE_ADDED"
    SUPPORTING = "SUPPORTING"

class RoomType(str, Enum):
    LECTURE_HALL = "LECTURE_HALL"
    LABORATORY = "LABORATORY"
    SEMINAR_ROOM = "SEMINAR_ROOM"
    WORKSHOP = "WORKSHOP"
