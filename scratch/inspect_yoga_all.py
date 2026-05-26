import json

json_path = r"f:\Desktop\Sata Solver\timetables\timetable_data.json"
with open(json_path, "r", encoding="utf-8") as f:
    data = json.load(f)

print("=== ALL OCCURRENCES OF YOGA ===")
for sec_id, sec_data in sorted(data["sections"].items()):
    grid_data = sec_data.get("dto", {}).get("grid_data", {})
    for day_idx, day_name in enumerate(["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]):
        for p in range(8):
            slot = str(day_idx * 8 + p)
            events = grid_data.get(slot, [])
            for e in events:
                if e and e.get("event_id"):
                    name = e.get("course_name", "").lower()
                    code = e.get("course_code", "").lower()
                    if "yoga" in name or "yoga" in code or "26gnn1007j" in code:
                        # Build occupancy profile of the day
                        occupancy = []
                        for p2 in range(8):
                            slot2 = str(day_idx * 8 + p2)
                            events2 = grid_data.get(slot2, [])
                            has_class2 = any(e2 and e2.get("event_id") for e2 in events2)
                            occupancy.append("X" if has_class2 else ".")
                        print(f"Section {sec_id} | {day_name} P{p+1} | Occupancy: {' '.join(occupancy)}")
                        break
