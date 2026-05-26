from typing import List, Dict, Tuple
from scheduler.normalization.base_normalizer import BaseNormalizer, logger, NormalizationError
from scheduler.domain_models.models import TimeWindow

class VisitingNormalizer(BaseNormalizer):
    """
    Parses Visiting.csv and returns restricted availability windows for visiting faculty.
    """
    def __init__(self):
        super().__init__("Visiting.csv")

    def normalize(self, data_dir: str) -> Dict[str, List[TimeWindow]]:
        """
        Parses Visiting.csv mapping FacultyID -> list of TimeWindows representing
        their exclusive teaching availability slots.
        """
        records = self._read_csv(data_dir)
        if not records:
            return {}

        # Validate headers
        first_row = records[0]
        self._validate_schema(list(first_row.keys()), ["FacultyID", "Day", "StartPeriod", "EndPeriod"])

        visiting_availability: Dict[str, List[TimeWindow]] = {}
        
        # Mapping standard day names to integer codes in case strings are passed
        day_mapping = {
            "MON": 0, "MONDAY": 0, "0": 0,
            "TUE": 1, "TUESDAY": 1, "1": 1,
            "WED": 2, "WEDNESDAY": 2, "2": 2,
            "THU": 3, "THURSDAY": 3, "3": 3,
            "FRI": 4, "FRIDAY": 4, "4": 4,
            "SAT": 5, "SATURDAY": 5, "5": 5,
            "SUN": 6, "SUNDAY": 6, "6": 6
        }

        for row in records:
            fac_id = row["FacultyID"]
            raw_day = row["Day"].upper()
            row_num = row["__row_num__"]

            if not fac_id or not raw_day:
                raise NormalizationError(
                    f"Row {row_num} in '{self.filename}' has blank FacultyID or Day values."
                )

            # Resolve day integer
            if raw_day in day_mapping:
                day_code = day_mapping[raw_day]
            else:
                try:
                    day_code = int(raw_day)
                    if not (0 <= day_code <= 6):
                        raise ValueError()
                except ValueError:
                    raise NormalizationError(
                        f"Invalid Day value '{raw_day}' at row {row_num} in '{self.filename}'."
                    )

            # Resolve periods
            try:
                start_p = int(row["StartPeriod"])
                end_p = int(row["EndPeriod"])
                if start_p < 0 or end_p < 0 or start_p > end_p:
                    raise ValueError()
            except ValueError:
                raise NormalizationError(
                    f"Invalid period range [{row.get('StartPeriod')}, {row.get('EndPeriod')}] "
                    f"at row {row_num} in '{self.filename}'."
                )

            window = TimeWindow(day=day_code, start_period=start_p, end_period=end_p)
            
            if fac_id not in visiting_availability:
                visiting_availability[fac_id] = []
            visiting_availability[fac_id].append(window)

        return visiting_availability
