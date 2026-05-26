import json

json_path = r"f:\Desktop\Sata Solver\timetables\timetable_data.json"
with open(json_path, "r", encoding="utf-8") as fh:
    data = json.load(fh)

print("Keys in solved timetable_data.json:")
for k in sorted(data.keys()):
    print(f"- {k}")
