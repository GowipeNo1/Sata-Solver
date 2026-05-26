from typing import List, Dict, Set, Tuple
from scheduler.normalization.base_normalizer import BaseNormalizer, logger, NormalizationError
from scheduler.domain_models.models import Faculty, TimeWindow, TimeSlot

class FacultyNormalizer(BaseNormalizer):
    """
    Builds canonical Faculty records by extracting profiles from workload,
    establishing loads, and mapping availability exclusions for regular & visiting staff.
    """
    def __init__(self):
        super().__init__("WORKLOAD.csv")

    def normalize(
        self, 
        data_dir: str, 
        visiting_availability: Dict[str, List[TimeWindow]],
        time_slots: List[TimeSlot],
        periods_per_day: int
    ) -> List[Faculty]:
        """
        Extracts unique faculties from WORKLOAD.csv, maps active workloads,
        and applies inverted availability masks for visiting staff.
        """
        records = self._read_csv(data_dir)
        if not records:
            return []

        # Validate headers
        first_row = records[0]
        self._validate_schema(list(first_row.keys()), ["FacultyID", "FacultyName", "Department"])

        faculties_dict: Dict[str, Dict] = {}

        # 1. Unique Roster Extraction
        for row in records:
            fac_id = row["FacultyID"]
            fac_name = row["FacultyName"]
            dept = row["Department"]
            row_num = row["__row_num__"]

            if not fac_id or not fac_name or not dept:
                raise NormalizationError(
                    f"Row {row_num} in '{self.filename}' has blank Faculty values."
                )

            if fac_id not in faculties_dict:
                # Default capacities for scheduling
                max_daily = int(row.get("MaxDailyLoad", "4"))
                max_weekly = int(row.get("MaxWeeklyLoad", "16"))
                
                faculties_dict[fac_id] = {
                    "id": fac_id,
                    "name": fac_name,
                    "department": dept,
                    "max_daily_load": max_daily,
                    "max_weekly_load": max_weekly,
                    "unavailable_windows": []
                }

        # 2. Visiting Exclusions Preprocessing
        # For visiting faculty: since they are ONLY available in the specific windows inside
        # Visiting.csv, we must INVERT these windows to form unavailable_windows constraints.
        for fac_id, fac_data in faculties_dict.items():
            if fac_id in visiting_availability:
                # Map active periods
                allowed_windows = visiting_availability[fac_id]
                unavailable = self._invert_availability_windows(allowed_windows, periods_per_day)
                fac_data["unavailable_windows"] = unavailable
                logger.info(
                    f"Applied inverted availability exclusions to Visiting Faculty '{fac_id}': "
                    f"({len(unavailable)} slots locked)."
                )

        # 3. Instantiate Pydantic models
        faculties = []
        for fac_id, data in faculties_dict.items():
            try:
                faculty = Faculty(
                    id=data["id"],
                    name=data["name"],
                    department=data["department"],
                    unavailable_windows=data["unavailable_windows"],
                    preferred_windows=[],
                    max_daily_load=data["max_daily_load"],
                    max_weekly_load=data["max_weekly_load"]
                )
                faculties.append(faculty)
            except Exception as e:
                raise NormalizationError(
                    f"Validation failed while instantiating Faculty '{fac_id}': {str(e)}"
                )

        return faculties

    def _invert_availability_windows(self, allowed: List[TimeWindow], periods_per_day: int) -> List[TimeWindow]:
        """
        Computes the complement of allowed windows to generate locked unavailable windows.
        """
        # Build set of allowed (day, period) coordinate points
        allowed_slots: Set[Tuple[int, int]] = set()
        for win in allowed:
            for p in range(win.start_period, win.end_period + 1):
                allowed_slots.add((win.day, p))

        # Generate complements
        unavailable_windows: List[TimeWindow] = []
        for day in range(5):  # Standard Mon-Fri academic week
            in_gap = False
            start_p = -1
            
            for p in range(periods_per_day):
                is_allowed = (day, p) in allowed_slots
                if not is_allowed:
                    if not in_gap:
                        in_gap = True
                        start_p = p
                else:
                    if in_gap:
                        unavailable_windows.append(TimeWindow(day=day, start_period=start_p, end_period=p - 1))
                        in_gap = False
            
            if in_gap:
                unavailable_windows.append(TimeWindow(day=day, start_period=start_p, end_period=periods_per_day - 1))

        return unavailable_windows
