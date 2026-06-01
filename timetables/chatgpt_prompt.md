# 🤖 ChatGPT Prompt & Context: Daily Workload Balance Constraint
### SRM University · SATA Timetable Hub

Copy the contents of this markdown file and paste it directly into ChatGPT/Claude to get an instant solution for the timetable solver backend.

---

## 🎯 The Goal
Currently, when generating timetables, the solver backend concentrates postgraduate classes (like **II Year M.Tech Section A** which only has **12 active periods per week**) on specific days (e.g. 4 on Mon, 1 on Tue, 4 on Thu, 3 on Fri), leaving Wednesday **completely empty (0 classes)**.

We want to add a **Daily Workload Balance / Spread Constraint** to the Google OR-Tools CP-SAT solver backend. If a cohort section has enough weekly classes (e.g., weekly event instances $\ge 5$), the solver **must schedule at least 1 class on every day (Monday to Friday)**, preventing any day from being left completely empty.

---

## 🛠️ The Architecture & Code Context

The timetable system runs a Next.js frontend on the client, which communicates with a **Python CP-SAT solver backend** at `scheduler/optimization/graph_solver.py`.

### 1. Decision Variables (from `graph_solver.py`):
Every class instance has registered decision variables inside `self.registry.event_vars[inst.id]`:
*   `start`: An integer variable `IntVar` representing the starting timeslot index (`0` to `39`).
*   `start_day`: An integer variable `IntVar` representing the day index (`0` = Mon, `1` = Tue, `2` = Wed, `3` = Thu, `4` = Fri).
    *   It is modeled using: `self.model.AddDivisionEquality(start_day, start_var, self.periods_per_day)`

### 2. Standard Constraints Structure:
All hard and soft constraints are appended to `self.model` in `GraphSolverEngine.apply_constraints()` inside `scheduler/optimization/graph_solver.py`.

---

## 📝 The Prompt to Give to ChatGPT

Paste the block below into ChatGPT:

```text
Hi! I am working on an academic timetable scheduling engine built using Python and Google OR-Tools CP-SAT solver. 

### The Problem:
For cohort sections with low weekly workloads (e.g., M.Tech cohorts with only 12 periods/week), the solver currently concentrates classes on a few days, leaving some days (like Wednesday) completely empty (0 classes). 

I want to add a hard constraint: "For any student cohort that has at least 5 weekly class instances, the solver must distribute the workload such that at least 1 class is scheduled on every day (Monday to Friday) so that no day is left completely empty."

### Code Context:
Here is how my solver is structured in Python using CP-SAT:
- `self.model` is a `cp_model.CpModel()` object.
- `self.cohorts` is a list of cohort objects.
- `self.instances` is a list of event instances.
- For each instance `inst`, the starting day index is `self.registry.event_vars[inst.id]["start_day"]` (an IntVar between 0 and 4 representing Mon-Fri).
- `self.days_per_week` is 5 (representing Monday to Friday).

Here is the exact start of my `apply_constraints` method:

```python
    def apply_constraints(self):
        """
        Applies graph-wide scheduling rules using efficient NoOverlap constraints.
        """
        # 1. Resource Collision Avoidance via CP-SAT's native NoOverlap
        for (res_type, res_id), intervals in self._resource_intervals.items():
            if len(intervals) > 1:
                self.model.AddNoOverlap(intervals)

        # 2. Day Spreading: instances of the same event spread across different days
        # ... [existing day spreading constraints] ...
```

Can you write a clean, optimized Python code snippet to add as a new constraint inside `apply_constraints` that enforces this daily presence constraint? Use efficient CP-SAT Boolean helper variables (`NewBoolVar` and `OnlyEnforceIf`) to sum class presence per day and assert a minimum of 1 class per day for eligible cohorts.
```

---

## 🚀 The Solution (You can also copy-paste this directly!)

If you want to bypass ChatGPT and add the solution directly to your codebase, here is the exact code block to append at the end of `apply_constraints` in `scheduler/optimization/graph_solver.py`:

```python
        # 7. Balanced Workload / Daily Spread Constraint:
        # Enforce that for any cohort with sufficient workload (weekly instances >= 5),
        # there must be at least 1 class scheduled on every day (Monday-Friday).
        for cohort in self.cohorts:
            cohort_instances = []
            for inst in self.instances:
                evt = self.events_dict[inst.parent_event_id]
                if cohort.id in evt.required_cohort_ids:
                    if inst.id in self.registry.event_vars:
                        cohort_instances.append(inst)
            
            # If the cohort has enough active classes to cover all 5 days
            if len(cohort_instances) >= 5:
                for d in range(self.days_per_week):
                    on_day = []
                    for inst in cohort_instances:
                        start_day_var = self.registry.event_vars[inst.id]["start_day"]
                        
                        # Create a boolean helper: is_on_day is True if start_day_var == d
                        is_on_day = self.model.NewBoolVar(f"cohort_{cohort.id}_inst_{inst.id}_on_d{d}")
                        self.model.Add(start_day_var == d).OnlyEnforceIf(is_on_day)
                        self.model.Add(start_day_var != d).OnlyEnforceIf(is_on_day.Not())
                        on_day.append(is_on_day)
                    
                    # Sum of classes on day d must be >= 1 (forces at least 1 class per day)
                    self.model.Add(sum(on_day) >= 1)
```

### Why this CP-SAT formulation is optimal:
1. **Uses Indicator Variables (`OnlyEnforceIf`):** It bridges the integer day variable (`start_day_var`) to a boolean switch (`is_on_day`) cleanly, which CP-SAT solves at peak efficiency.
2. **Dynamic Workload Eligibility:** It checks `if len(cohort_instances) >= 5` before enforcing, ensuring it doesn't break the model for low-credit courses (like a minor subject section that might only have 2 or 3 total periods per week).

---

## 🕒 Year 4 (IV Year) Fast-Track 7-Period Timing Structure

Year 4 cohorts follow a 7-period daily structure (skipping the standard morning break). In the 8-period system database model, Period 5 (slot index 4 of each day) is locked as Lunch, and the 7 academic periods map to:
- Period 1 (8:00-8:50) -> Slot index 0
- Period 2 (8:50-9:40) -> Slot index 1
- Morning Break -> Skipped
- Period 3 (10:00-10:50) -> Slot index 2
- Period 4 (10:50-11:40) -> Slot index 3
- Lunch Break (11:40-12:30) -> Slot index 4 (Locked / Empty)
- Period 5 (12:30-1:15) -> Slot index 5
- Period 6 (1:15-2:00) -> Slot index 6
- Period 7 (2:00-2:45) -> Slot index 7

