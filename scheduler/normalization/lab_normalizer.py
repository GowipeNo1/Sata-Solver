from typing import List, Dict, Set
from scheduler.normalization.base_normalizer import BaseNormalizer, NormalizationError
from scheduler.domain_models.models import Lab, Room

class LabNormalizer(BaseNormalizer):
    """
    Normalizes LAB.csv, processes equipment tags, and checks referential integrity against rooms.
    """
    def __init__(self):
        super().__init__("LAB.csv")

    def normalize(self, data_dir: str, existing_rooms: List[Room]) -> List[Lab]:
        records = self._read_csv(data_dir)
        if not records:
            return []

        # Validate headers
        first_row = records[0]
        self._validate_schema(list(first_row.keys()), ["LabID", "RoomID", "SpecializedCapacity"])

        # Construct set of valid room IDs for referential integrity
        valid_room_ids = {room.id for room in existing_rooms}

        labs = []
        for row in records:
            lab_id = row["LabID"]
            room_id = row["RoomID"]
            row_num = row["__row_num__"]

            if not lab_id or not room_id:
                raise NormalizationError(
                    f"Row {row_num} in '{self.filename}' has blank LabID or RoomID values."
                )

            # Check referential integrity
            if room_id not in valid_room_ids:
                raise NormalizationError(
                    f"Referential integrity failure at row {row_num} in '{self.filename}': "
                    f"RoomID '{room_id}' does not exist inside room records."
                )

            # Resolve capacity
            try:
                spec_capacity = int(row["SpecializedCapacity"])
                if spec_capacity <= 0:
                    raise ValueError()
            except ValueError:
                raise NormalizationError(
                    f"Invalid SpecializedCapacity '{row.get('SpecializedCapacity')}' at row {row_num} in '{self.filename}'."
                )

            # Process comma-separated equipment tags
            raw_tags = row.get("EquipmentTags", "")
            equipment_tags = {tag.strip().upper() for tag in raw_tags.split(",") if tag.strip()}

            try:
                lab = Lab(
                    id=lab_id,
                    room_id=room_id,
                    equipment_tags=equipment_tags,
                    specialized_capacity=spec_capacity
                )
                labs.append(lab)
            except Exception as e:
                raise NormalizationError(
                    f"Validation failed while instantiating Lab '{lab_id}': {str(e)}"
                )

        return labs
