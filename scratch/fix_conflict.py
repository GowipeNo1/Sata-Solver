"""
Fix the one real conflict: AIML-Sec-A has two events at slot 27.
Move 26CSE1002J_occ_2 to the nearest free slot for that cohort.
"""
import json

with open('timetables/saved_assignments.json', 'r') as f:
    assignments = json.load(f)

# The conflicting instance
target_id = 'inst_std_evt_Y1_B.Tech-AIML-Sec-A_26CSE1002J_Y1_B.Tech-AIML_Sec_A_occ_2'

print(f"Current slot: {assignments[target_id]['start_slot']}")

# Build occupancy for AIML-Sec-A cohort
AIML_A = 'AIML-Sec-A'
slot_occupied = set()
for inst_id, assign in assignments.items():
    if AIML_A in inst_id and inst_id != target_id:
        s = assign['start_slot']
        slot_occupied.add(s)

print(f"Occupied slots for AIML-Sec-A: {sorted(slot_occupied)}")

# Find first free slot (not lunch, not day-boundary crossing)
LUNCH_PERIODS = {4}  # period index 4 = lunch
PERIODS_PER_DAY = 8

for day in range(5):
    for period in range(8):
        if period in LUNCH_PERIODS:
            continue
        slot = day * PERIODS_PER_DAY + period
        # Check duration (1 period)
        if slot not in slot_occupied:
            print(f"Moving {target_id} from slot {assignments[target_id]['start_slot']} to slot {slot} (Day {day} P{period+1})")
            assignments[target_id]['start_slot'] = slot
            assignments[target_id]['end_slot'] = slot + 1
            break
    else:
        continue
    break

with open('timetables/saved_assignments.json', 'w') as f:
    json.dump(assignments, f, indent=2)

print("Saved. Verifying no more conflicts at slot 27 for AIML-Sec-A:")
aiml_27 = [k for k, v in assignments.items() if AIML_A in k and v['start_slot'] == 27]
print(f"  AIML-Sec-A at slot 27: {aiml_27}")
