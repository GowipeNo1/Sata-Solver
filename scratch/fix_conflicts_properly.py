"""
Proper conflict fixer:
- Extracts cohort from instance ID (handles Y1, Y2, Y3, Y4, all programs)
- Builds complete cohort + room occupancy from saved_assignments.json alone
- Tracks visited slots per instance to prevent oscillation loops
- Runs until pipeline is clean or gives up with a clear message
"""
import json, subprocess, sys, re, os

PERIODS_PER_DAY = 8
TOTAL_SLOTS = 40
LUNCH_PERIOD = 4
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def extract_cohort(inst_id):
    """Extract cohort string from instance ID."""
    for prefix in ['inst_std_evt_', 'inst_shared_evt_', 'inst_elective_evt_']:
        if inst_id.startswith(prefix):
            rest = inst_id[len(prefix):]
            parts = rest.split('_')
            cohort_parts = []
            for part in parts:
                # Course codes start with 2 digits then a letter (e.g. 21CSE, 26GNN)
                if re.match(r'^\d{2}[A-Z]', part):
                    break
                cohort_parts.append(part)
            return '_'.join(cohort_parts)
    return inst_id  # fallback

def build_occupancy(assignments, skip_id=None):
    """Build cohort and room slot occupancy from all assignments except skip_id."""
    cohort_slots = {}  # cohort -> set of slots used
    room_slots = {}    # room -> set of slots used

    for inst_id, assign in assignments.items():
        if inst_id == skip_id:
            continue
        start = assign['start_slot']
        end = assign['end_slot']
        room = assign.get('room_id')
        cohort = extract_cohort(inst_id)

        for s in range(start, end):
            cohort_slots.setdefault(cohort, set()).add(s)
            if room:
                room_slots.setdefault(room, set()).add(s)

    return cohort_slots, room_slots

def find_free_slot(inst_id, assign, cohort_slots, room_slots, visited_slots, duration=1):
    """Find first slot free for this instance's cohort + room, skipping visited slots."""
    cohort = extract_cohort(inst_id)
    room = assign.get('room_id')

    # Try preferred day first (same day as current slot), then scan all days
    current_day = assign['start_slot'] // PERIODS_PER_DAY
    day_order = [current_day] + [d for d in range(5) if d != current_day]

    for day in day_order:
        for period in range(PERIODS_PER_DAY):
            if period == LUNCH_PERIOD:
                continue
            slot = day * PERIODS_PER_DAY + period
            if slot in visited_slots:
                continue
            # Check duration fits (no day overflow, no lunch crossing)
            fits = True
            for s in range(slot, slot + duration):
                if s // PERIODS_PER_DAY != day or s % PERIODS_PER_DAY == LUNCH_PERIOD:
                    fits = False
                    break
            if not fits:
                continue
            # Check cohort and room free
            cohort_ok = all(s not in cohort_slots.get(cohort, set()) for s in range(slot, slot + duration))
            room_ok = not room or all(s not in room_slots.get(room, set()) for s in range(slot, slot + duration))
            if cohort_ok and room_ok:
                return slot

    return None  # No free slot found

def run_pipeline():
    result = subprocess.run(
        [sys.executable, 'render_project_timetables.py'],
        capture_output=True, text=True, cwd=BASE
    )
    return result.returncode, result.stderr + result.stdout

def parse_conflict(output):
    m = re.search(r"between event '([^']+)' and event '([^']+)'", output)
    slot_m = re.search(r"at slot (\d+)", output)
    if m and slot_m:
        return m.group(1), m.group(2), int(slot_m.group(1))
    return None, None, None

MAX_ITER = 100

# Per-instance visited slots tracker (persists across iterations)
visited_slots_map = {}

print("=== Comprehensive conflict fixer ===\n")

for iteration in range(1, MAX_ITER + 1):
    returncode, output = run_pipeline()

    if returncode == 0:
        print(f"SUCCESS: Pipeline clean after {iteration - 1} fixes!")
        break

    inst_a, inst_b, conflict_slot = parse_conflict(output)
    if inst_b is None:
        print("Could not parse conflict. Last output:")
        print(output[-600:])
        break

    print(f"Iter {iteration:02d}: Conflict at slot {conflict_slot} "
          f"(Day {conflict_slot//8} P{conflict_slot%8+1}) -> {inst_b}")

    with open(os.path.join(BASE, 'timetables', 'saved_assignments.json'), 'r') as f:
        assignments = json.load(f)

    if inst_b not in assignments:
        print(f"  Warning: {inst_b} not found in assignments. Trying inst_a={inst_a}")
        inst_b = inst_a
        if inst_b not in assignments:
            print("  Neither instance found. Aborting.")
            break

    assign = assignments[inst_b]
    duration = assign['end_slot'] - assign['start_slot']

    # Track visited slots for this instance to prevent oscillation
    visited = visited_slots_map.setdefault(inst_b, set())
    visited.add(conflict_slot)
    visited.add(assign['start_slot'])  # mark current position too

    cohort_slots, room_slots = build_occupancy(assignments, skip_id=inst_b)
    free_slot = find_free_slot(inst_b, assign, cohort_slots, room_slots, visited, duration)

    if free_slot is None:
        print(f"  FAILED: No free slot found for {inst_b} (visited={sorted(visited)})")
        print(f"     Cohort: {extract_cohort(inst_b)}, Room: {assign.get('room_id')}")
        break

    print(f"  -> Moving to Day {free_slot//8} P{free_slot%8+1} (slot {free_slot})")
    assignments[inst_b]['start_slot'] = free_slot
    assignments[inst_b]['end_slot'] = free_slot + duration

    with open(os.path.join(BASE, 'timetables', 'saved_assignments.json'), 'w') as f:
        json.dump(assignments, f, indent=2)

else:
    print(f"\n❌ Exhausted {MAX_ITER} iterations without fully resolving conflicts.")
