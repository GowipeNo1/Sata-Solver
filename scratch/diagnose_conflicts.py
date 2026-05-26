import json

with open('timetables/saved_assignments.json', 'r') as f:
    assignments = json.load(f)

# Group all instances by (cohort_prefix, slot) using the instance ID
# ID format: inst_std_evt_{COHORT}_{COURSECODE}_{COHORT2}_occ_{N}
# We determine cohort by checking which cohort IDs appear in known section names

# Find all collision pairs: same slot, instance IDs that share a cohort string
# We detect cohort from the instance ID: everything between 'inst_std_evt_' and the course code
# Since the instance ID encodes the section like 'Y1_B.Tech-AIML-Sec-A', we can group

slot_to_insts = {}
for inst_id, assign in assignments.items():
    s = assign['start_slot']
    slot_to_insts.setdefault(s, []).append(inst_id)

# For each slot, find instances that share a cohort section string
SECTIONS = [
    'Y1_B.Tech-AI-Sec-A', 'Y1_B.Tech-AIML-Sec-A', 'Y1_B.Tech-AIML-Sec-B',
    'Y1_B.Tech-CS-Sec-A', 'Y1_B.Tech-BDA_Sec_A', 'Y1_Cloud_Computing_Sec_A'
]

conflicts = []
for slot, inst_ids in sorted(slot_to_insts.items()):
    for sec in SECTIONS:
        sec_insts = [i for i in inst_ids if sec.replace('-', '_') in i.replace('-', '_')]
        if len(sec_insts) > 1:
            conflicts.append((slot, sec, sec_insts))

print(f"Total slot conflicts found: {len(conflicts)}")
for slot, sec, ids in conflicts[:20]:
    day = slot // 8
    period = slot % 8 + 1
    print(f"  Day {day} P{period} (slot {slot}) | {sec}:")
    for i in ids:
        print(f"    {i}")
