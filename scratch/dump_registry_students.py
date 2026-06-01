import json
import os

reg_path = r"F:\Desktop\Attendance SRM\software\domains\identity\data\registry.json"
if os.path.exists(reg_path):
    with open(reg_path, "r", encoding="utf-8-sig") as f:
        data = json.load(f)
    print(f"Index | ID | Name | Class Name | Department | Year")
    for idx, item in enumerate(data):
        print(f"{idx} | {item.get('student_id')} | {item.get('name')} | {item.get('class_name')} | {item.get('department')} | {item.get('year')}")
else:
    print("registry.json not found")
