import re
from typing import List, Dict, Set
from scheduler.normalization.base_normalizer import BaseNormalizer, logger, NormalizationError
from scheduler.domain_models.models import Section, Subject

class WorkloadNormalizer(BaseNormalizer):
    """
    Normalizes sections and cross-references workload schedules to establish
    cohort course requirements and class assignments. Supports splitting combined section names.
    """
    def __init__(self):
        # Base on class_incharge as the source of section truth
        super().__init__("class_incharge.csv")

    def normalize(
        self, 
        data_dir: str, 
        existing_subjects: List[Subject]
    ) -> List[Section]:
        """
        Parses class_incharge.csv and cross-references with WORKLOAD.csv
        to populate section subjects and home-room targets.
        """
        records = self._read_csv(data_dir)
        
        # Valid subjects for referential integrity checks
        valid_subject_ids = {s.id for s in existing_subjects}
        subjects_dict = {s.id: s for s in existing_subjects}
        
        sections_dict: Dict[str, Dict] = {}

        # 1. Roster loading
        if records:
            # Validate headers
            first_row = records[0]
            self._validate_schema(list(first_row.keys()), ["SectionID", "ClassInchargeFacultyID"])

            for row in records:
                raw_sec_id = row["SectionID"]
                fac_incharge = row["ClassInchargeFacultyID"]
                row_num = row["__row_num__"]

                if not raw_sec_id or not fac_incharge:
                    raise NormalizationError(
                        f"Row {row_num} in '{self.filename}' contains blank SectionID or ClassInchargeFacultyID values."
                    )

                # Split raw section name
                parts = re.split(r'\s*(?:&|\+|\band\b)\s*', raw_sec_id)
                section_ids = [p.strip() for p in parts if p.strip()]

                # Fetch student count (default to 50 if missing)
                try:
                    student_count = int(row.get("StudentCount", "50"))
                except ValueError:
                    student_count = 50

                # Split student capacity evenly among constituent sections
                if len(section_ids) > 1:
                    student_count = max(10, student_count // len(section_ids))

                for sec_id in section_ids:
                    if sec_id not in sections_dict:
                        sections_dict[sec_id] = {
                            "id": sec_id,
                            "name": f"Section {sec_id}",
                            "student_count": student_count,
                            "core_subject_ids": set(),
                            "elective_subject_ids": set()
                        }

        # 2. Workload parsing for course-section bindings
        # Reads WORKLOAD.csv directly using custom parsing utility
        workload_file = BaseNormalizer("WORKLOAD.csv")
        workload_records = workload_file._read_csv(data_dir)
        
        if workload_records:
            # Validate headers
            first_row = workload_records[0]
            workload_file._validate_schema(list(first_row.keys()), ["SectionID", "SubjectCode"])

            for row in workload_records:
                raw_sec_id = row["SectionID"]
                sub_code = row["SubjectCode"]
                row_num = row["__row_num__"]

                if not raw_sec_id or not sub_code:
                    raise NormalizationError(
                        f"Row {row_num} in 'WORKLOAD.csv' has blank SectionID or SubjectCode values."
                    )

                # Check subject referential integrity
                if sub_code not in valid_subject_ids:
                    raise NormalizationError(
                        f"Referential integrity failure at row {row_num} in 'WORKLOAD.csv': "
                        f"SubjectCode '{sub_code}' does not exist inside subject records."
                    )

                # Split raw section name
                parts = re.split(r'\s*(?:&|\+|\band\b)\s*', raw_sec_id)
                section_ids = [p.strip() for p in parts if p.strip()]

                for sec_id in section_ids:
                    # Self-healing: If section was not declared in class_incharge.csv, register it
                    if sec_id not in sections_dict:
                        logger.warning(
                            f"SectionID '{sec_id}' referenced in WORKLOAD.csv at row {row_num} was not declared in class_incharge.csv. "
                            f"Auto-creating section profile."
                        )
                        sections_dict[sec_id] = {
                            "id": sec_id,
                            "name": f"Section {sec_id}",
                            "student_count": 30, # Default cohort slice capacity
                            "core_subject_ids": set(),
                            "elective_subject_ids": set()
                        }

                    # Route standard subjects to core_subject_ids and elective subjects to elective_subject_ids
                    subject = subjects_dict[sub_code]
                    sub_type_str = subject.type.value if hasattr(subject.type, "value") else str(subject.type)
                    if sub_type_str == "ELECTIVE":
                        sections_dict[sec_id]["elective_subject_ids"].add(sub_code)
                    else:
                        sections_dict[sec_id]["core_subject_ids"].add(sub_code)

        # 3. Instantiate canonical Pydantic objects
        sections = []
        for sec_id, data in sections_dict.items():
            try:
                section = Section(
                    id=data["id"],
                    name=data["name"],
                    student_count=data["student_count"],
                    core_subject_ids=list(data["core_subject_ids"]),
                    elective_subject_ids=list(data["elective_subject_ids"])
                )
                sections.append(section)
            except Exception as e:
                raise NormalizationError(
                    f"Validation failed while instantiating Section '{sec_id}': {str(e)}"
                )

        return sections

