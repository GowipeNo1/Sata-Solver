import re
from typing import List, Dict, Tuple, Any
from scheduler.normalization.base_normalizer import BaseNormalizer, logger, NormalizationError
from scheduler.domain_models.models import CohortGroup, SharedTeachingBlock, Subject, Section

class CohortNormalizer(BaseNormalizer):
    """
    Detects and normalizes combined cohort sections in WORKLOAD.csv,
    generating CohortGroup and SharedTeachingBlock models, and linking them to sections.
    """
    def __init__(self):
        super().__init__("WORKLOAD.csv")

    def normalize(
        self,
        data_dir: str,
        subjects_dict: Dict[str, Subject],
        sections_dict: Dict[str, Section]
    ) -> Tuple[List[CohortGroup], List[SharedTeachingBlock]]:
        """
        Parses WORKLOAD.csv to detect combined section IDs (e.g. 'BDA & CC'),
        creates CohortGroup and SharedTeachingBlock instances, and validates referential integrity.
        Updates sections in sections_dict to include the shared subjects.
        """
        records = self._read_csv(data_dir)
        if not records:
            return [], []

        # Validate headers
        first_row = records[0]
        self._validate_schema(list(first_row.keys()), ["SectionID", "SubjectCode"])

        cohort_groups_dict: Dict[str, CohortGroup] = {}
        shared_blocks: List[SharedTeachingBlock] = []

        for row in records:
            raw_sec_id = row["SectionID"]
            sub_code = row["SubjectCode"]
            row_num = row["__row_num__"]

            if not raw_sec_id or not sub_code:
                continue

            # Split combined section name
            parts = re.split(r'\s*(?:&|\+|\band\b)\s*', raw_sec_id)
            section_ids = [p.strip() for p in parts if p.strip()]

            if len(section_ids) < 2:
                # Standard single section, not a cohort group
                continue

            # Generate unique cohort ID and name
            # e.g., "BDA & CC" -> "CG-BDA_CC"
            clean_sec_ids = [s.replace(" ", "_").replace("-", "_") for s in section_ids]
            cohort_id = f"CG-{''.join(clean_sec_ids)}"
            cohort_name = f"Cohort of {' + '.join(section_ids)}"

            # 1. Create or update CohortGroup
            if cohort_id not in cohort_groups_dict:
                # Verify that constituent sections exist in sections_dict. If not, auto-create.
                for sec_id in section_ids:
                    if sec_id not in sections_dict:
                        logger.warning(
                            f"[COHORT] Section '{sec_id}' in combined cohort '{raw_sec_id}' was not declared in class_incharge.csv. "
                            f"Auto-creating section profile."
                        )
                        sections_dict[sec_id] = Section(
                            id=sec_id,
                            name=f"Section {sec_id}",
                            student_count=30, # Default split capacity
                            core_subject_ids=[],
                            elective_subject_ids=[]
                        )
                
                cohort_group = CohortGroup(
                    id=cohort_id,
                    name=cohort_name,
                    section_ids=section_ids
                )
                cohort_groups_dict[cohort_id] = cohort_group

            # 2. Check subject referential integrity
            subject = subjects_dict.get(sub_code)
            if not subject:
                raise NormalizationError(
                    f"Referential integrity failure at row {row_num} in 'WORKLOAD.csv': "
                    f"Shared subject '{sub_code}' does not exist inside subject records."
                )

            # 3. Create SharedTeachingBlock
            block_id = f"SB-{cohort_id}-{sub_code}"
            if not any(sb.id == block_id for sb in shared_blocks):
                # Ensure the subject code is registered in each constituent section's core subjects list
                for sec_id in section_ids:
                    sec = sections_dict[sec_id]
                    if sub_code not in sec.core_subject_ids:
                        updated_core_subjects = list(sec.core_subject_ids) + [sub_code]
                        # Recreate immutable Section model with updated list of core subjects
                        sections_dict[sec_id] = Section(
                            id=sec.id,
                            name=sec.name,
                            student_count=sec.student_count,
                            core_subject_ids=updated_core_subjects,
                            allowed_room_ids=None, # Maintain optional compatibility
                            elective_subject_ids=list(sec.elective_subject_ids)
                        )

                # Extract faculty from workload row
                fac_id = row.get("FacultyID")
                faculty_ids = [fac_id] if fac_id else (subject.faculty_ids if subject.faculty_ids else ["FAC-SMITH"])

                shared_block = SharedTeachingBlock(
                    id=block_id,
                    cohort_group_id=cohort_id,
                    subject_id=sub_code,
                    faculty_ids=faculty_ids,
                    weekly_hours=subject.weekly_hours,
                    contiguous_required=subject.contiguous_required,
                    requires_lab=subject.requires_lab,
                    allowed_room_ids=subject.allowed_room_ids
                )
                shared_blocks.append(shared_block)

        return list(cohort_groups_dict.values()), shared_blocks
