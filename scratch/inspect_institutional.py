import json
import os

data_path = os.path.join(os.path.dirname(__file__), "..", "timetables", "timetable_data.json")
with open(data_path, "r", encoding="utf-8") as f:
    data = json.load(f)

inst = data.get("institutional", {})
print("Institutional keys:", list(inst.keys()))
for k, v in inst.items():
    if isinstance(v, dict):
        print(f" - {k} keys:", list(v.keys())[:10])
    elif isinstance(v, list):
        print(f" - {k} list size: {len(v)}")
        if len(v) > 0:
            print(f"   sample: {v[0]}")
