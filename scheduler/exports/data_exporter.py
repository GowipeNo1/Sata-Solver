import json

class DataExporter:
    """
    Exports the generated timetable to structured formats (JSON, CSV).
    """
    def export_to_json(self, schedule_blocks: list, output_path: str):
        """Exports ScheduleBlock objects to a JSON file."""
        data = [
            {
                "subject_id": b.subject_id,
                "faculty_ids": b.faculty_ids,
                "room_id": b.room_id,
                "section_id": b.section_id,
                "time_slot_ids": b.time_slot_ids
            }
            for b in schedule_blocks
        ]
        with open(output_path, 'w') as f:
            json.dump(data, f, indent=4)
