import json
import os

full_path = r"F:\Desktop\Attendance SRM\software\domains\attendance\data\timetable.json"
if os.path.exists(full_path):
    with open(full_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    print(json.dumps(data, indent=2))
else:
    print("timetable.json not found")
