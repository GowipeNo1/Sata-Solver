import json
import os

fac_path = r"F:\Desktop\Attendance SRM\software\domains\identity\data\faculty.json"
if os.path.exists(fac_path):
    with open(fac_path, "r", encoding="utf-8-sig") as f:
        data = json.load(f)
    print("Faculty list:")
    print(json.dumps(data, indent=2))
else:
    print("faculty.json not found")
