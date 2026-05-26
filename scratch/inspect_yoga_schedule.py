import json

json_path = r"f:\Desktop\Sata Solver\timetables\timetable_data.json"
with open(json_path, "r", encoding="utf-8") as f:
    data = json.load(f)

print("=== YOGA AND OTHER NAMESAKE SCHEDULES ===")
for sec_id, sec_data in sorted(data["sections"].items()):
    grid_data = sec_data.get("dto", {}).get("grid_data", {})
    
    # We want to check for each day:
    # 1. Is there a namesake subject (like yoga)?
    # 2. What slot is it scheduled in?
    # 3. What are the scheduled slots before it? Are there gaps (free periods) right before it?
    for day_idx, day_name in enumerate(["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]):
        day_slots = [str(day_idx * 8 + p) for p in range(8)]
        
        # Check if there is a namesake subject on this day
        namesake_event = None
        namesake_slot = None
        for slot in day_slots:
            events = grid_data.get(slot, [])
            for e in events:
                if e and e.get("event_id"):
                    evt_id = e["event_id"]
                    # check keywords
                    name = e.get("subject_name", "").lower()
                    code = e.get("subject_code", "").lower()
                    if "yoga" in name or "yoga" in code:
                        namesake_event = e
                        namesake_slot = int(slot) % 8
                        break
            if namesake_event:
                break
                
        if namesake_event:
            # Check the occupancy profile of this day for this section
            occupancy = []
            for p in range(8):
                slot = str(day_idx * 8 + p)
                events = grid_data.get(slot, [])
                has_class = any(e and e.get("event_id") for e in events)
                occupancy.append("X" if has_class else ".")
            
            # Find the number of free slots immediately preceding the namesake slot
            # starting from the last class before it
            free_before = 0
            has_class_before = False
            for p in range(namesake_slot - 1, -1, -1):
                if occupancy[p] == ".":
                    free_before += 1
                else:
                    has_class_before = True
                    break
            
            if has_class_before and free_before > 0:
                print(f"Section {sec_id} | {day_name} | Occupancy: {' '.join(occupancy)}")
                print(f"  Namesake: {namesake_event['subject_name']} ({namesake_event['subject_code']}) at P{namesake_slot+1}")
                print(f"  Gap of {free_before} period(s) before it!")
