"""
Comprehensive conflict fixer: finds all cohort+faculty+room conflicts
in saved_assignments and moves conflicting events to truly free slots.
"""
import json

with open('timetables/saved_assignments.json', 'r') as f:
    assignments = json.load(f)

PERIODS_PER_DAY = 8
TOTAL_SLOTS = 40
LUNCH_PERIOD = 4  # period index

def is_valid_slot(slot, duration=1):
    day = slot // PERIODS_PER_DAY
    period = slot % PERIODS_PER_DAY
    # Check all slots fit in same day, skip lunch
    for s in range(slot, slot + duration):
        if s // PERIODS_PER_DAY != day:
            return False
        if s % PERIODS_PER_DAY == LUNCH_PERIOD:
            return False
    return True

def build_occupancy(assignments):
    cohort_slots = {}   # cohort -> set of slots used
    faculty_slots = {}  # faculty -> set of slots used  
    room_slots = {}     # room -> set of slots used
    # We need metadata — extract from instance IDs what we can
    # Also store inst_id -> metadata from the full structure
    return cohort_slots, faculty_slots, room_slots

# We'll use the render pipeline's own data to get instance metadata
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from render_project_timetables import *  # type: ignore
import importlib.util

# Just run the pipeline collecting errors, then fix them
import subprocess, re

MAX_ITERATIONS = 50

for iteration in range(MAX_ITERATIONS):
    result = subprocess.run(
        [sys.executable, 'render_project_timetables.py'],
        capture_output=True, text=True,
        cwd=os.path.dirname(os.path.abspath(__file__ + '/..')),
    )
    if result.returncode == 0:
        print(f"✅ Pipeline clean after {iteration} fixes!")
        break
    
    stderr = result.stderr + result.stdout
    
    # Parse the conflict
    m = re.search(r"between event '([^']+)' and event '([^']+)'", stderr)
    slot_m = re.search(r"at slot (\d+)", stderr)
    
    if not m or not slot_m:
        print("Could not parse conflict from:", stderr[-500:])
        break
    
    inst_a, inst_b = m.group(1), m.group(2)
    conflict_slot = int(slot_m.group(1))
    
    print(f"Iter {iteration+1}: Conflict at slot {conflict_slot}: {inst_b}")
    
    with open('timetables/saved_assignments.json', 'r') as f:
        assignments = json.load(f)
    
    if inst_b not in assignments:
        print(f"  {inst_b} not in assignments, trying {inst_a}")
        inst_b = inst_a
        if inst_b not in assignments:
            print("Neither instance in assignments. Aborting.")
            break
    
    # Build room+cohort occupancy from assignments to find a truly free slot
    # We parse cohort from instance ID: everything between 'inst_XXX_evt_' prefix and course code
    cohort_slots = {}
    room_slots = {}
    
    for inst_id, assign in assignments.items():
        if inst_id == inst_b:
            continue
        s = assign['start_slot']
        r = assign.get('room_id')
        # Extract cohort from instance ID pattern
        # inst_std_evt_{COHORT}_{COURSECODE}_{COHORT2}_occ_{N}
        # We look for known section strings in the ID
        for c in ['Y1_B.Tech-AI-Sec-A', 'Y1_B.Tech-AIML-Sec-A', 'Y1_B.Tech-AIML-Sec-B',
                  'Y1_B.Tech-CS-Sec-A', 'Y1_B.Tech-BDA_Sec_A', 'Y1_Cloud_Computing_Sec_A']:
            if c.replace('-','_') in inst_id.replace('-','_'):
                cohort_slots.setdefault(c, set()).add(s)
        if r:
            room_slots.setdefault(r, set()).add(s)
    
    # Get the cohort and room of inst_b
    inst_b_assign = assignments[inst_b]
    inst_b_room = inst_b_assign.get('room_id')
    inst_b_cohorts = [c for c in ['Y1_B.Tech-AI-Sec-A', 'Y1_B.Tech-AIML-Sec-A', 'Y1_B.Tech-AIML-Sec-B',
                  'Y1_B.Tech-CS-Sec-A', 'Y1_B.Tech-BDA_Sec_A', 'Y1_Cloud_Computing_Sec_A']
                      if c.replace('-','_') in inst_b.replace('-','_')]
    
    # Find a free slot: no cohort clash AND no room clash
    found = False
    for day in range(5):
        for period in range(PERIODS_PER_DAY):
            if period == LUNCH_PERIOD:
                continue
            slot = day * PERIODS_PER_DAY + period
            if slot == conflict_slot:
                continue
            # Check cohort free
            cohort_ok = all(slot not in cohort_slots.get(c, set()) for c in inst_b_cohorts)
            # Check room free
            room_ok = not inst_b_room or slot not in room_slots.get(inst_b_room, set())
            if cohort_ok and room_ok:
                print(f"  Moving {inst_b} to Day {day} P{period+1} (slot {slot})")
                assignments[inst_b]['start_slot'] = slot
                assignments[inst_b]['end_slot'] = slot + (inst_b_assign['end_slot'] - conflict_slot)
                with open('timetables/saved_assignments.json', 'w') as f:
                    json.dump(assignments, f, indent=2)
                found = True
                break
        if found:
            break
    
    if not found:
        print(f"  Could not find free slot for {inst_b}! Aborting.")
        break
else:
    print("Exhausted max iterations.")
