import json
import os

data_path = os.path.join(os.path.dirname(__file__), "..", "timetables", "timetable_data.json")
with open(data_path, "r", encoding="utf-8") as f:
    data = json.load(f)

print("Top-level keys:", list(data.keys()))
if "elective_groups" in data:
    print("Elective groups sample:", list(data["elective_groups"])[:5])
