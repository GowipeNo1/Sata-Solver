import json
import os

software_path = r"F:\Desktop\Attendance SRM\software"

full_path = os.path.join(software_path, r"domains\timetable\data\schedule.json")
if os.path.exists(full_path):
    print(f"\n==================== domains\\timetable\\data\\schedule.json ====================")
    try:
        with open(full_path, "r", encoding="utf-8-sig") as f:
            data = json.load(f)
        print("Type of data:", type(data))
        if isinstance(data, dict):
            print("Keys:", list(data.keys()))
            for k, v in list(data.items())[:3]:
                val_str = str(v)
                print(f"  {k}: {val_str[:200]}")
        elif isinstance(data, list):
            print("Length:", len(data))
            print("Sample of first item:", data[0] if len(data) > 0 else "empty")
    except Exception as e:
        print("Error loading:", e)
else:
    print("domains\\timetable\\data\\schedule.json not found")
