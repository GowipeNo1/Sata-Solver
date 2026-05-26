import json
import os
import sys
import re

# Increase recursion limit for deep search
sys.setrecursionlimit(5000)

# Ensure parent directory is in Python path
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE)

from render_project_timetables import load_srm_excel_profile
from scheduler.normalization.graph_converter import GraphConverter
from scheduler.domain_models.institutional_event import InstitutionalEvent
from scheduler.occupancy.cohort_participation_resolver import CohortParticipationResolver

excel_path = os.path.join(BASE, "Faculty Subject (1) (1).xlsx")
saved_path = os.path.join(BASE, "timetables", "saved_assignments.json")
# Redirect stdout to a file internally in unbuffered/line-buffered mode
sys.stdout = open(os.path.join(BASE, "scratch", "test_output.log"), "w", encoding="utf-8", buffering=1)
print("[1] Loading Excel profile...")
subjects, faculties, rooms, sections, calendar, cohort_groups, shared_blocks, sync_clusters, elective_groups, section_home_rooms = load_srm_excel_profile(excel_path)

print("[2] Converting to graph...")
graph_data = GraphConverter.convert_to_graph(
    sections=sections,
    subjects=subjects,
    faculties=faculties,
    rooms=rooms,
    cohort_groups=cohort_groups,
    shared_blocks=shared_blocks,
    elective_groups=elective_groups
)

events_by_id = {e.id: e for e in graph_data["events"]}
instances_by_id = {i.id: i for i in graph_data["instances"]}

print(f"Loaded {len(instances_by_id)} event instances.")

# Load active assignments from disk
with open(saved_path, 'r', encoding='utf-8') as f:
    assignments = json.load(f)

# Build InstitutionalEvent definitions (same as render_project_timetables.py)
event_defs = {}
for inst_id, inst in instances_by_id.items():
    evt_node = events_by_id[inst.parent_event_id]
    is_elective = evt_node.id.startswith("elective_evt_")
    event_defs[inst_id] = InstitutionalEvent(
        event_id=inst_id,
        course_code=evt_node.subject_code,
        course_name=evt_node.name,
        participating_cohorts=list(evt_node.required_cohort_ids),
        faculty_ids=list(evt_node.required_faculty_ids),
        duration_slots=inst.duration_periods,
        required_room_type=str(evt_node.required_room_type),
        requires_lab=(evt_node.subject_type == "LAB"),
        session_type="LAB" if evt_node.subject_type == "LAB" else "LECTURE",
        recurrence_pattern=f"OCCURRENCE_{inst.instance_index}",
        metadata={"elective": is_elective or (evt_node.subject_type == "LAB")}
    )

# Helper to group parallel/synced instances
def get_related_instances(start_id):
    queue = [start_id]
    related = [start_id]
    
    inst = instances_by_id[start_id]
    parent_evt = events_by_id[inst.parent_event_id]
    
    is_lca = parent_evt.subject_code.startswith("26LCA")
    
    eg_found = None
    for eg in elective_groups:
        if any(sub_id in inst.parent_event_id for sub_id in eg.subject_ids):
            eg_found = eg
            break
            
    while queue:
        curr_id = queue.pop(0)
        curr_inst = instances_by_id[curr_id]
        curr_evt = events_by_id[curr_inst.parent_event_id]
        
        for other_id, other_inst in instances_by_id.items():
            if other_id in related:
                continue
            other_evt = events_by_id[other_inst.parent_event_id]
            
            if other_inst.instance_index != curr_inst.instance_index:
                continue
                
            match = False
            if other_evt.subject_code == curr_evt.subject_code:
                match = True
            elif is_lca and other_evt.subject_code.startswith("26LCA"):
                match = True
            elif eg_found and any(sub_id in other_inst.parent_event_id for sub_id in eg_found.subject_ids):
                match = True
                
            if match:
                related.append(other_id)
                queue.append(other_id)
                
    return related

# Map each instance ID to its group
instance_groups = {}
for inst_id in instances_by_id:
    if inst_id not in instance_groups:
        grp = get_related_instances(inst_id)
        for member_id in grp:
            instance_groups[member_id] = grp

# Helper to check if slot is valid
def is_valid_slot(inst_id, slot):
    duration = instances_by_id[inst_id].duration_periods
    day = slot // 8
    for s in range(slot, slot + duration):
        if s // 8 != day or s % 8 == 4:
            return False
    return True

# Build slot occupancy from working assignments
def build_occupancy(assigns):
    so = {} # cohort -> slot -> set of ids
    fo = {} # faculty -> slot -> set of ids
    ro = {} # room -> slot -> set of ids
    
    for inst_id, assign in assigns.items():
        start = assign["start_slot"]
        if start < 0:
            continue
        inst = instances_by_id[inst_id]
        evt = event_defs[inst_id]
        dur = inst.duration_periods
        room = assign.get("room_id")
        
        for s in range(start, start + dur):
            for c in evt.participating_cohorts:
                so.setdefault(c, {}).setdefault(s, set()).add(inst_id)
            for f in evt.faculty_ids:
                fo.setdefault(f, {}).setdefault(s, set()).add(inst_id)
            if room:
                ro.setdefault(room, {}).setdefault(s, set()).add(inst_id)
                
    return so, fo, ro

# Get groups conflicting with `group` at `slot`
def get_group_conflicts(group, slot, current_assigns):
    group_set = set(group)
    conflicts = set()
    
    # Save slots
    saved_slots = {}
    for gid in group:
        saved_slots[gid] = current_assigns[gid]["start_slot"]
        current_assigns[gid]["start_slot"] = slot
        current_assigns[gid]["end_slot"] = slot + instances_by_id[gid].duration_periods
        
    so, fo, ro = build_occupancy(current_assigns)
    
    for member_id in group:
        inst = instances_by_id[member_id]
        evt = event_defs[member_id]
        dur = inst.duration_periods
        room = current_assigns[member_id].get("room_id")
        
        for s in range(slot, slot + dur):
            # Cohort overlap check using CohortParticipationResolver
            for c in evt.participating_cohorts:
                for oid in so.get(c, {}).get(s, []):
                    if oid not in group_set:
                        if CohortParticipationResolver.is_collision(c, event_defs[member_id], event_defs[oid]):
                            conflicts.add(oid)
                            
            # Faculty overlap check
            for f in evt.faculty_ids:
                for oid in fo.get(f, {}).get(s, []):
                    if oid not in group_set:
                        conflicts.add(oid)
                        
            # Room overlap check
            if room:
                for oid in ro.get(room, {}).get(s, []):
                    if oid not in group_set:
                        conflicts.add(oid)
                        
    # Restore slots
    for gid in group:
        current_assigns[gid]["start_slot"] = saved_slots[gid]
        current_assigns[gid]["end_slot"] = saved_slots[gid] + instances_by_id[gid].duration_periods
        
    conflict_leads = set()
    for oid in conflicts:
        g = instance_groups[oid]
        if g:
            conflict_leads.add(g[0])
            
    return [instance_groups[lead] for lead in conflict_leads]

# Backtracking algorithm
MAX_NODES = 2000
node_count = 0
path_assignments = {} # lead_id -> slot

def search(pending):
    global node_count
    node_count += 1
    if node_count > MAX_NODES:
        return False
        
    if not pending:
        return True
        
    current_group = pending[0]
    lead_id = current_group[0]
    original_slot = assignments[lead_id]["start_slot"]
    current_old_slot = assignments[lead_id]["start_slot"]
    
    # Generate candidates
    candidates = []
    for slot in range(40):
        if not is_valid_slot(lead_id, slot):
            continue
            
        if path_assignments.get(lead_id) == slot:
            continue
            
        conflicts = get_group_conflicts(current_group, slot, assignments)
        candidates.append((slot, conflicts, len(conflicts)))
        
    # Sort candidates
    current_day = current_old_slot // 8
    candidates.sort(key=lambda x: (
        x[2], # conflict count
        0 if x[0] == original_slot else 1, # prefer original
        abs(x[0] // 8 - current_day) # prefer same day
    ))
    
    for slot, conflicts, _ in candidates:
        saved = {}
        for gid in current_group:
            saved[gid] = assignments[gid]["start_slot"]
            assignments[gid]["start_slot"] = slot
            assignments[gid]["end_slot"] = slot + instances_by_id[gid].duration_periods
            
        path_assignments[lead_id] = slot
        
        # Build next pending
        next_pending = pending[1:]
        for conf_grp in conflicts:
            conf_lead = conf_grp[0]
            if conf_lead != lead_id and not any(g[0] == conf_lead for g in next_pending):
                next_pending.append(conf_grp)
                
        if search(next_pending):
            return True
            
        # Backtrack
        if lead_id in path_assignments:
            del path_assignments[lead_id]
        for gid in current_group:
            assignments[gid]["start_slot"] = saved[gid]
            assignments[gid]["end_slot"] = saved[gid] + instances_by_id[gid].duration_periods
            
    return False

# Detect current conflicts
print("[3] Detecting current conflicts...")
so, fo, ro = build_occupancy(assignments)
conflict_instances = set()
for inst_id, assign in assignments.items():
    inst = instances_by_id[inst_id]
    evt = event_defs[inst_id]
    start = assign["start_slot"]
    dur = inst.duration_periods
    room = assign.get("room_id")
    
    for s in range(start, start + dur):
        # Cohorts using CohortParticipationResolver
        for c in evt.participating_cohorts:
            busy = so.get(c, {}).get(s, set())
            if len(busy) > 1:
                for b in busy:
                    if b != inst_id:
                        if CohortParticipationResolver.is_collision(c, event_defs[inst_id], event_defs[b]):
                            conflict_instances.add(inst_id)
        # Faculty
        for f in evt.faculty_ids:
            busy = fo.get(f, {}).get(s, set())
            if len(busy) > 1:
                conflict_instances.update(busy)
        # Room
        if room:
            busy = ro.get(room, {}).get(s, set())
            if len(busy) > 1:
                conflict_instances.update(busy)

if not conflict_instances:
    print("No conflicts detected! Saved assignments are already clean.")
    sys.exit(0)

print(f"Detected {len(conflict_instances)} conflicting instance IDs. Examples:")
count = 0
for inst_id in sorted(list(conflict_instances)):
    if count >= 10:
        break
    inst = instances_by_id[inst_id]
    evt = event_defs[inst_id]
    start = assignments[inst_id]["start_slot"]
    # Find what it conflicts with
    conflicting = []
    for s in range(start, start + inst.duration_periods):
        # Cohorts
        for c in evt.participating_cohorts:
            busy = so.get(c, {}).get(s, set())
            for b in busy:
                if b != inst_id and CohortParticipationResolver.is_collision(c, event_defs[inst_id], event_defs[b]):
                    conflicting.append(f"Cohort {c} overlap with {b} at slot {s}")
        # Faculty
        for f in evt.faculty_ids:
            busy = fo.get(f, {}).get(s, set())
            for b in busy:
                if b != inst_id:
                    conflicting.append(f"Faculty {f} overlap with {b} at slot {s}")
        # Room
        room = assignments[inst_id].get("room_id")
        if room:
            busy = ro.get(room, {}).get(s, set())
            for b in busy:
                if b != inst_id:
                    conflicting.append(f"Room {room} overlap with {b} at slot {s}")
    if conflicting:
        print(f"  - {inst_id} at slot {start}:")
        for conf in conflicting[:3]:
            print(f"    * {conf}")
        count += 1

conflict_groups = []
seen_leads = set()
for c_id in conflict_instances:
    grp = instance_groups[c_id]
    lead = grp[0]
    if lead not in seen_leads:
        seen_leads.add(lead)
        conflict_groups.append(grp)

print(f"Attempting to resolve conflicts across {len(conflict_groups)} groups...")
import time
start_t = time.time()
success = search(conflict_groups)
duration = time.time() - start_t

if success:
    print(f"SUCCESS: Backtracking resolved all conflicts in {duration:.4f}s ({node_count} nodes checked).")
    # Write back to disk
    with open(saved_path, 'w', encoding='utf-8') as f:
        json.dump(assignments, f, indent=2)
    print("Saved assignments updated on disk.")
else:
    print(f"FAILED: Could not find conflict-free resolution after checking {node_count} nodes.")
