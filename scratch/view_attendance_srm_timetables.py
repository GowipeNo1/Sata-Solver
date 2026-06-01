import json
import os

software_path = r"F:\Desktop\Attendance SRM\software"

for path in [
    r"domains\timetable\data\schedule.json",
    r"domains\attendance\data\timetable.json"
]:
    full_path = os.path.join(software_path, path)
    if os.path.exists(full_path):
        print(f"\n==================== {path} ====================")
        try:
            with open(full_path, "r", encoding="utf-8") as f:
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
        print(f"{path} not found at {full_path}")
