from typing import List, Dict
from scheduler.normalization.base_normalizer import BaseNormalizer, NormalizationError
from scheduler.domain_models.enums import RoomType
from scheduler.domain_models.models import Room

class RoomNormalizer(BaseNormalizer):
    """
    Normalizes rooms.csv into canonical Room domain models.
    """
    def __init__(self):
        super().__init__("rooms.csv")

    def normalize(self, data_dir: str) -> List[Room]:
        records = self._read_csv(data_dir)
        if not records:
            return []

        # Validate headers
        first_row = records[0]
        self._validate_schema(list(first_row.keys()), ["RoomID", "RoomName", "Type", "Capacity", "Building"])

        rooms = []
        type_mapping = {
            "LECTURE_HALL": RoomType.LECTURE_HALL,
            "LECTURE HALL": RoomType.LECTURE_HALL,
            "LECTURE": RoomType.LECTURE_HALL,
            "LABORATORY": RoomType.LABORATORY,
            "LAB": RoomType.LABORATORY,
            "SEMINAR_ROOM": RoomType.SEMINAR_ROOM,
            "SEMINAR ROOM": RoomType.SEMINAR_ROOM,
            "WORKSHOP": RoomType.WORKSHOP
        }

        for row in records:
            room_id = row["RoomID"]
            room_name = row["RoomName"]
            raw_type = row["Type"].upper()
            row_num = row["__row_num__"]

            if not room_id or not room_name or not raw_type:
                raise NormalizationError(
                    f"Row {row_num} in '{self.filename}' has blank Room attributes."
                )

            # Resolve capacity
            try:
                capacity = int(row["Capacity"])
                if capacity <= 0:
                    raise ValueError()
            except ValueError:
                raise NormalizationError(
                    f"Invalid Capacity '{row.get('Capacity')}' at row {row_num} in '{self.filename}'."
                )

            # Map room type
            resolved_type = type_mapping.get(raw_type, RoomType.LECTURE_HALL)

            try:
                room = Room(
                    id=room_id,
                    name=room_name,
                    type=resolved_type,
                    capacity=capacity,
                    building=row["Building"]
                )
                rooms.append(room)
            except Exception as e:
                raise NormalizationError(
                    f"Validation failed while instantiating Room '{room_id}': {str(e)}"
                )

        return rooms
