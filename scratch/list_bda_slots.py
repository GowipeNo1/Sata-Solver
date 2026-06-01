import json

with open("timetables/saved_assignments.json", "r", encoding="utf-8") as f:
    data = json.load(f)

def print_cohort_schedule(cohort_name):
    print(f"\n==================== {cohort_name} ====================")
    slots = {}
    for k, v in data.items():
        if cohort_name in k or ("shared" in k and cohort_name.replace("Y4_", "").replace("-Sec-A", "") in k and "Y4" in k):
            start = v["start_slot"]
            slots[start] = k

    days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
    for day_idx, day_name in enumerate(days):
        print(f"\n{day_name}:")
        for period in range(8):
            slot = day_idx * 8 + period
            if slot in slots:
                print(f"  Period {period+1} (slot {slot}): {slots[slot]}")
            else:
                print(f"  Period {period+1} (slot {slot}): FREE")

print_cohort_schedule("Y4_B.Tech-BDA-Sec-A")
print_cohort_schedule("Y4_B.Tech-CSBS-Sec-A")
