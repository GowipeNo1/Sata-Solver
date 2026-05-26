import re
from typing import List, Dict, Tuple, Any
from scheduler.normalization.base_normalizer import BaseNormalizer, logger, NormalizationError
from scheduler.domain_models.models import ElectiveGroup, Subject

class ElectiveNormalizer(BaseNormalizer):
    """
    Detects parallel elective streams in SUBJECT_LIST.csv (e.g. French, German, Japanese, Yoga)
    and automatically aggregates them into a unified, synchronized ElectiveGroup placeholder block.
    """
    def __init__(self):
        super().__init__("SUBJECT_LIST.csv")

    def normalize(
        self,
        data_dir: str,
        existing_subjects: List[Subject]
    ) -> List[ElectiveGroup]:
        """
        Scans normalized subjects to find elective streams, groups them,
        and generates canonical ElectiveGroup models.
        """
        # Group subjects by their potential elective track
        # e.g., French, German, and Japanese are language electives
        language_subjects = []
        yoga_subjects = []
        other_electives = []

        for sub in existing_subjects:
            sub_type_str = sub.type.value if hasattr(sub.type, "value") else str(sub.type)
            is_elective = (sub_type_str == "ELECTIVE")
            
            # Check by name heuristics as well
            name_lower = sub.name.lower()
            code_lower = sub.code.lower()
            
            is_lang = any(lang in name_lower or lang in code_lower for lang in ["french", "german", "japanese", "lang", "fr101", "ger101", "jap101"])
            is_yoga = "yoga" in name_lower or "yoga" in code_lower

            if is_elective or is_lang:
                if is_lang:
                    language_subjects.append(sub)
                elif is_yoga:
                    yoga_subjects.append(sub)
                else:
                    other_electives.append(sub)

        elective_groups = []

        # 1. Create LANGUAGE_BLOCK ElectiveGroup if multiple language electives exist
        if len(language_subjects) >= 1:
            sub_ids = [s.id for s in language_subjects]
            weekly_hours = max(s.weekly_hours for s in language_subjects)
            contig = max(s.contiguous_required for s in language_subjects)
            
            lang_group = ElectiveGroup(
                id="LANGUAGE_BLOCK",
                name="Language Elective Block",
                subject_ids=sub_ids,
                weekly_hours=weekly_hours,
                contiguous_required=contig,
                placeholder_mode=True,
                synchronized=True
            )
            elective_groups.append(lang_group)
            logger.info(f"[ELECTIVE] Successfully grouped languages {sub_ids} into ElectiveGroup 'LANGUAGE_BLOCK'.")

        # 2. Create YOGA_BLOCK if yoga electives exist
        if len(yoga_subjects) >= 1:
            sub_ids = [s.id for s in yoga_subjects]
            weekly_hours = max(s.weekly_hours for s in yoga_subjects)
            contig = max(s.contiguous_required for s in yoga_subjects)
            
            yoga_group = ElectiveGroup(
                id="YOGA_BLOCK",
                name="Yoga Elective Block",
                subject_ids=sub_ids,
                weekly_hours=weekly_hours,
                contiguous_required=contig,
                placeholder_mode=True,
                synchronized=True
            )
            elective_groups.append(yoga_group)
            logger.info(f"[ELECTIVE] Successfully grouped yoga subjects {sub_ids} into ElectiveGroup 'YOGA_BLOCK'.")

        return elective_groups
