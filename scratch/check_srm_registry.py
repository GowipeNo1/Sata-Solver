import json
import os

reg_path = r"F:\Desktop\Attendance SRM\software\domains\identity\data\registry.json"
if os.path.exists(reg_path):
    with open(reg_path, "r", encoding="utf-8-sig") as f:
        data = json.load(f)
    print("Total students in registry.json:", len(data))
    class_names = set()
    for item in data:
        class_names.add(item.get("class_name"))
    print("Class names in registry.json:", class_names)
    print("Sample student:")
    if len(data) > 0:
        print(data[0])
else:
    print("registry.json not found")
