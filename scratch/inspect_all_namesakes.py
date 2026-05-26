import json

json_path = r"f:\Desktop\Sata Solver\timetables\timetable_data.json"
with open(json_path, "r", encoding="utf-8") as f:
    data = json.load(f)

keywords = ['library', 'seminar', 'project', 'placement', 'career', 'guidance', 'connect', 'reasoning', 'skill', 'ethics', 'art', 'nss', 'ncc', 'yoga']

print("=== ALL NAMESAKE SCHEDULES & GAP CHECK ===")
gap_count = 0
namesake_count = 0

for sec_id, sec_data in sorted(data["sections"].items()):
    grid_data = sec_data.get("dto", {}).get("grid_data", {})
    
    for day_idx, day_name in enumerate(["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]):
        day_slots = [str(day_idx * 8 + p) for p in range(8)]
        
        # Build occupancy profile
        occupancy = []
        for p in range(8):
            slot = str(day_idx * 8 + p)
            events = grid_data.get(slot, [])
            has_class = any(e and e.get("event_id") for e in events)
            occupancy.append("X" if has_class else ".")
            
        for p in range(8):
            slot = str(day_idx * 8 + p)
            events = grid_data.get(slot, [])
            for e in events:
                if e and e.get("event_id"):
                    name = e.get("course_name", "").lower()
                    code = e.get("course_code", "").lower()
                    if any(kw in name or kw in code for kw in keywords):
                        namesake_count += 1
                        
                        # Find the number of free slots immediately preceding this namesake slot
                        free_before = 0
                        has_class_before = False
                        for prev_p in range(p - 1, -1, -1):
                            if occupancy[prev_p] == ".":
                                free_before += 1
                            else:
                                has_class_before = True
                                break
                        
                        # Note: we exclude the lunch period (P5, index 4) from being counted as an avoidable gap
                        # because P5 is always free.
                        actual_gap = False
                        if has_class_before and free_before > 0:
                            # If the only free slot before it is P5 (index 4), it's just the lunch slot.
                            # But if there are other free slots, it's an avoidable gap.
                            free_slots = []
                            for prev_p in range(p - 1, -1, -1):
                                if occupancy[prev_p] == ".":
                                    free_slots.append(prev_p)
                                else:
                                    break
                            
                            avoidable_free_slots = [fs for fs in free_slots if fs != 4]
                            if avoidable_free_slots:
                                actual_gap = True
                                gap_count += 1
                                print(f"Section {sec_id} | {day_name} | Occupancy: {' '.join(occupancy)}")
                                print(f"  Namesake: {e['course_name']} ({e['course_code']}) at P{p+1}")
                                print(f"  Avoidable Gap at slots: {[fs+1 for fs in avoidable_free_slots]}")

print(f"\nTotal Namesake occurrences checked: {namesake_count}")
print(f"Total Avoidable Gaps found: {gap_count}")
