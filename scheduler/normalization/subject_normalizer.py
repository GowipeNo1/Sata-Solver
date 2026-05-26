import re
from typing import List, Dict, Set, Tuple
from scheduler.normalization.base_normalizer import BaseNormalizer, logger, NormalizationError
from scheduler.domain_models.enums import SubjectType, SubjectPriority
from scheduler.domain_models.models import Subject

class SubjectNormalizer(BaseNormalizer):
    """
    Normalizes SUBJECT_LIST.csv and handles semantic attribute and type inferences.
    """
    def __init__(self):
        super().__init__("SUBJECT_LIST.csv")

    def normalize(self, data_dir: str) -> List[Subject]:
        records = self._read_csv(data_dir)
        if not records:
            return []

        # Validate headers
        first_row = records[0]
        self._validate_schema(list(first_row.keys()), ["SubjectCode", "SubjectName"])

        subjects = []
        for row in records:
            subject_code = row["SubjectCode"]
            subject_name = row["SubjectName"]
            row_num = row["__row_num__"]

            if not subject_code or not subject_name:
                raise NormalizationError(
                    f"Invalid record at row {row_num} in '{self.filename}': SubjectCode and SubjectName cannot be blank."
                )

            # 1. Subject Type Inference
            # Priority: Explicit CSV column > Code suffix heuristics
            raw_type = row.get("Type", "").upper()
            inferred_type = self._infer_subject_type(subject_code, raw_type)

            # 2. Priority Inference
            raw_priority = row.get("Priority", "").upper()
            priority = self._infer_priority(inferred_type, raw_priority)

            # 3. Weekly Hours & Contiguity mapping
            try:
                weekly_hours = int(row.get("WeeklyHours", "3"))
                if weekly_hours <= 0:
                    raise ValueError()
            except ValueError:
                logger.warning(
                    f"Invalid WeeklyHours '{row.get('WeeklyHours')}' in row {row_num} of {self.filename}. Defaulting to 3."
                )
                weekly_hours = 3

            try:
                # Labs default to 2 contiguous hours; theory defaults to 1
                default_contig = 2 if inferred_type == SubjectType.LAB else 1
                contiguous_required = int(row.get("ContiguousRequired", str(default_contig)))
                if contiguous_required <= 0 or contiguous_required > weekly_hours:
                    raise ValueError()
            except ValueError:
                logger.warning(
                    f"Invalid ContiguousRequired '{row.get('ContiguousRequired')}' in row {row_num} of {self.filename}. "
                    f"Applying default based on subject type: {default_contig}."
                )
                contiguous_required = default_contig

            # 4. Synchronization Group for JOINT sessions
            sync_group = row.get("SyncGroup", None)
            if inferred_type == SubjectType.JOINT and not sync_group:
                # Auto-generate sync group using root code without the section suffix if any
                # e.g., "19CS301J" -> group is "J-19CS301J"
                sync_group = f"J-{subject_code}"

            # 5. Lab and Room requirements
            requires_lab = inferred_type == SubjectType.LAB or row.get("RequiresLab", "").upper() == "TRUE"
            
            allowed_rooms_raw = row.get("AllowedRooms", "")
            allowed_rooms = None
            if allowed_rooms_raw:
                allowed_rooms = {r.strip() for r in allowed_rooms_raw.split(",") if r.strip()}

            # Create Pydantic subject model
            try:
                subject = Subject(
                    id=subject_code,
                    code=subject_code,
                    name=subject_name,
                    type=inferred_type,
                    priority=priority,
                    weekly_hours=weekly_hours,
                    contiguous_required=contiguous_required,
                    sync_group=sync_group,
                    energy_weight=float(row.get("EnergyWeight", "1.0")),
                    requires_lab=requires_lab,
                    allowed_room_ids=allowed_rooms
                )
                subjects.append(subject)
            except Exception as e:
                raise NormalizationError(
                    f"Constraint failure at row {row_num} in '{self.filename}' while building Subject '{subject_code}': {str(e)}"
                )

        return subjects

    def _infer_subject_type(self, code: str, raw_type: str) -> SubjectType:
        """Infers subject type using code suffixes or explicit column types."""
        # 1. Match explicit mappings
        type_mapping = {
            "THEORY": SubjectType.THEORY,
            "LAB": SubjectType.LAB,
            "PRACTICAL": SubjectType.LAB,
            "JOINT": SubjectType.JOINT,
            "ELECTIVE": SubjectType.ELECTIVE,
            "VALUE_ADDED": SubjectType.VALUE_ADDED,
            "VAC": SubjectType.VALUE_ADDED
        }
        if raw_type in type_mapping:
            return type_mapping[raw_type]

        # 2. Match heuristics by course code suffix
        # e.g., Codes ending in T = THEORY, P or L = LAB, J = JOINT
        if re.search(r"[a-zA-Z]+T$", code) or re.search(r"T\d*$", code):
            return SubjectType.THEORY
        elif re.search(r"[a-zA-Z]+P$", code) or re.search(r"[a-zA-Z]+L$", code) or re.search(r"P\d*$", code):
            return SubjectType.LAB
        elif re.search(r"[a-zA-Z]+J$", code) or re.search(r"J\d*$", code):
            return SubjectType.JOINT
        elif "ELECTIVE" in code.upper():
            return SubjectType.ELECTIVE
        
        # Default fallback
        return SubjectType.THEORY

    def _infer_priority(self, sub_type: SubjectType, raw_priority: str) -> SubjectPriority:
        """Determines scheduling priorities based on type and raw values."""
        priority_mapping = {
            "CORE": SubjectPriority.CORE,
            "ELECTIVE": SubjectPriority.ELECTIVE,
            "VAC": SubjectPriority.VAC,
            "VALUE_ADDED": SubjectPriority.VAC,
            "SUPPORTING": SubjectPriority.SUPPORTING
        }
        if raw_priority in priority_mapping:
            return priority_mapping[raw_priority]
            
        if sub_type == SubjectType.VALUE_ADDED:
            return SubjectPriority.VAC
        elif sub_type == SubjectType.ELECTIVE:
            return SubjectPriority.ELECTIVE
            
        return SubjectPriority.CORE
