import json
import os

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
data_path = os.path.join(BASE, "timetables", "timetable_data.json")

with open(data_path, "r", encoding="utf-8") as f:
    database = json.load(f)

print("Sections in timetable_data.json:")
for sec_id in sorted(database["sections"].keys()):
    print(f"  - {sec_id}")
