import json

json_path = r"f:\Desktop\Sata Solver\timetables\timetable_data.json"
with open(json_path, "r", encoding="utf-8") as f:
    data = json.load(f)

print("=== CHECKING PERIOD 1 OCCUPANCY FOR ALL SECTIONS ===")
total_possible = 21 * 5
filled_count = 0
free_slots = []

for sec_id, sec_data in sorted(data["sections"].items()):
    grid_data = sec_data.get("dto", {}).get("grid_data", {})
    # Slots of P1 (Period Index 0) for each day:
    # Monday: 0
    # Tuesday: 8
    # Wednesday: 16
    # Thursday: 24
    # Friday: 32
    sec_free_days = []
    for day_idx, day_name in enumerate(["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]):
        slot_id = str(day_idx * 8)
        events = grid_data.get(slot_id, [])
        # Check if there is any scheduled event in this slot
        is_filled = False
        for e in events:
            if e and e.get("event_id"):
                is_filled = True
                break
        if is_filled:
            filled_count += 1
        else:
            sec_free_days.append(day_name)
    if sec_free_days:
        free_slots.append((sec_id, sec_free_days))

print(f"Total P1 Slots: {total_possible}")
print(f"Filled P1 Slots: {filled_count} ({filled_count / total_possible * 100:.2f}%)")
print(f"Free P1 Slots: {total_possible - filled_count}")
if free_slots:
    print("\nSections with Free P1 Slots:")
    for sec_id, days in free_slots:
        print(f"  - {sec_id}: Free on {', '.join(days)}")
else:
    print("\nAll Period 1 slots are 100% occupied for all sections!")
