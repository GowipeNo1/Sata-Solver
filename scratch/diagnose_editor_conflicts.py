import json
import os

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
data_path = os.path.join(BASE, "timetables", "timetable_data.json")

with open(data_path, "r", encoding="utf-8") as f:
    database = json.load(f)

# Replicate editor's initDatabase()
instances = {}
for sec_id, section in database["sections"].items():
    grid = section["dto"]["grid_data"]
    for slot_str, evts in grid.items():
        slot = int(slot_str)
        for ev in evts:
            if not ev or not ev.get("event_id"):
                continue
            id_ = ev["event_id"]
            if id_ not in instances:
                instances[id_] = {
                    "id": id_,
                    "slots": [],
                    "room_id": ev.get("room_assigned"),
                    "course_code": ev.get("course_code"),
                    "course_name": ev.get("course_name"),
                    "instructors": [],
                    "cohorts": [],
                    "is_elective": ev.get("is_elective", False)
                }
            if slot not in instances[id_]["slots"]:
                instances[id_]["slots"].append(slot)
            
            # Accumulate cohorts
            cohorts = ev.get("cohorts", [])
            if cohorts:
                for c in cohorts:
                    if c not in instances[id_]["cohorts"]:
                        instances[id_]["cohorts"].append(c)
            elif sec_id not in instances[id_]["cohorts"]:
                instances[id_]["cohorts"].append(sec_id)
                
            # Accumulate instructors
            instructors = ev.get("instructors", [])
            for f in instructors:
                if f not in instances[id_]["instructors"]:
                    instances[id_]["instructors"].append(f)

# Sort slots and determine start_slot and duration
original_assignments = {}
for id_, inst in instances.items():
    inst["slots"].sort()
    inst["start_slot"] = inst["slots"][0]
    inst["duration"] = len(inst["slots"])
    original_assignments[id_] = {
        "start_slot": inst["start_slot"],
        "end_slot": inst["start_slot"] + inst["duration"],
        "room_id": inst["room_id"]
    }

current_assignments = original_assignments

# Replicate rebuildOccupancyMaps()
section_occupancy = {}
faculty_occupancy = {}
room_occupancy = {}

for id_, inst in instances.items():
    assign = current_assignments[id_]
    start = assign["start_slot"]
    dur = inst["duration"]
    
    for s in range(start, start + dur):
        for c in inst["cohorts"]:
            section_occupancy.setdefault(c, {}).setdefault(s, []).append(id_)
        for f in inst["instructors"]:
            faculty_occupancy.setdefault(f, {}).setdefault(s, []).append(id_)
        r = assign["room_id"]
        if r:
            room_occupancy.setdefault(r, {}).setdefault(s, []).append(id_)

# Replicate resolveParticipation and isCohortCollision
def resolve_participation(inst_id):
    inst = instances[inst_id]
    code = inst["course_code"].upper()
    name = inst["course_name"].lower()
    is_lab = code.endswith("P") or "lab" in name or "practice" in name
    is_elective = inst["is_elective"] or inst_id.startswith("inst_elective_evt_") or "elective_evt_" in inst_id
    if is_lab or is_elective:
        return "PARTIAL"
    return "FULL"

def is_cohort_collision(inst_id, other_id):
    type_a = resolve_participation(inst_id)
    type_b = resolve_participation(other_id)
    if type_a == "FULL" or type_b == "FULL":
        return True
    return False

# Replicate checkConflictsForCard
def check_conflicts_for_card(inst_id, start_slot):
    inst = instances[inst_id]
    dur = inst["duration"]
    conflicts = []
    
    for s in range(start_slot, start_slot + dur):
        # Cohorts
        for c in inst["cohorts"]:
            busy = section_occupancy.get(c, {}).get(s, [])
            if len(busy) > 1:
                for other_id in busy:
                    if other_id != inst_id:
                        if is_cohort_collision(inst_id, other_id):
                            conflicts.append(f"Cohort {c} double booked with {instances[other_id]['course_code']}")
                            
        # Faculty
        for f in inst["instructors"]:
            busy = faculty_occupancy.get(f, {}).get(s, [])
            if len(busy) > 1:
                for other_id in busy:
                    if other_id != inst_id:
                        conflicts.append(f"Faculty {f} double booked with {instances[other_id]['course_code']}")
                        
        # Room
        r = current_assignments[inst_id]["room_id"]
        if r:
            busy = room_occupancy.get(r, {}).get(s, [])
            if len(busy) > 1:
                for other_id in busy:
                    if other_id != inst_id:
                        conflicts.append(f"Room {r} double booked with {instances[other_id]['course_code']}")
                        
    return conflicts

# Scan conflicts
total_conflicts = 0
counted = set()
for id_, inst in instances.items():
    if id_.startswith("inst_elective_evt_"):
        continue
    assign = current_assignments[id_]
    conflicts = check_conflicts_for_card(id_, assign["start_slot"])
    if conflicts and id_ not in counted:
        total_conflicts += 1
        counted.add(id_)
        if total_conflicts <= 10:
            print(f"Conflict on {id_} (code={inst['course_code']}, slot={assign['start_slot']}):")
            for c in conflicts[:3]:
                print(f"  * {c}")

print(f"\nTotal conflict-heavy instances detected: {total_conflicts}")
