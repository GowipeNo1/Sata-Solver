# Excel-Free Timetable Input Specification

To make timetable automation simpler and eliminate complex Excel worksheets, we can represent the academic profile as a single, clean, and intuitive JSON configuration file.

Here is the specification and template for this format.

---

## 1. Simplified JSON Input Template

You can save this configuration as `academic_profile.json`.

```json
{
  "academic_year": "2025-2026",
  "semester_type": "ODD",
  "calendar": {
    "days_per_week": 5,
    "periods_per_day": 8,
    "lunch_period_index": 4
  },
  "rooms": [
    {
      "room_id": "BW202",
      "name": "Lecture Room BW202",
      "type": "LECTURE_HALL",
      "capacity": 60
    },
    {
      "room_id": "LAB-1",
      "name": "Computer Lab 1",
      "type": "LABORATORY",
      "capacity": 60
    }
  ],
  "subjects": [
    {
      "course_code": "26CYB1002J",
      "course_name": "Chemistry for Computer Science",
      "type": "LECTURE",
      "weekly_hours": 3
    },
    {
      "course_code": "26MEE1001L",
      "course_name": "Workshop Practice",
      "type": "LAB",
      "weekly_hours": 2
    }
  ],
  "faculties": [
    {
      "faculty_id": "Dr. Arun Nehru",
      "name": "Dr. J. Arun Nehru",
      "department": "CSE"
    },
    {
      "faculty_id": "TBD_MECH",
      "name": "TBD Mechanical Faculty",
      "department": "MECH"
    }
  ],
  "cohorts": [
    {
      "cohort_id": "Y1_B.Tech-AI-Sec-A",
      "year": "Y1",
      "semester": "I",
      "branch": "B.Tech-AI",
      "section": "A",
      "home_room_id": "BW208"
    }
  ],
  "teachings": [
    {
      "cohort_id": "Y1_B.Tech-AI-Sec-A",
      "course_code": "26CYB1002J",
      "assigned_faculty_ids": ["Dr. Arun Nehru"]
    },
    {
      "cohort_id": "Y1_B.Tech-AI-Sec-A",
      "course_code": "26MEE1001L",
      "assigned_faculty_ids": ["TBD_MECH"],
      "preferred_room_id": "LAB-1"
    }
  ]
}
```

---

## 2. Interactive Admin Web Interface (Proposed)

We can add a new tab to your **Interactive Editor** called **"Academic Profile Editor"** that lets you manage this setup visually:

### Step 1: Select Year, Sem, and Class
A dropdown interface lets you filter down to a specific target class:
* **Year:** `[Year 1 ▾]`
* **Semester:** `[Sem 1 ▾]`
* **Cohort/Section:** `[B.Tech AI - Section A ▾]`

### Step 2: Assign Subjects and Teachers
Once the class is selected, a grid will load showing:
1. **Subjects** that belong to this semester and year.
2. A dropdown next to each subject to assign **handling teachers**.
3. A dropdown next to each lab/workshop subject to assign **designated labs**.

| Subject Code | Subject Name | Type | Assigned Teacher | Assigned Room / Lab |
| :--- | :--- | :--- | :--- | :--- |
| **26CYB1002J** | Chemistry for CS | Lecture | `[Dr. J. Arun Nehru ▾]` | `[BW208 (Home) ▾]` |
| **26MEE1001L** | Workshop Practice | Lab | `[TBD Mechanical ▾]` | `[LAB-1 ▾]` |

* The interface will write directly to `academic_profile.json` on the server and trigger the CP-SAT solver automatically to schedule the new entries conflict-free!

---

## Constraint System Specification

<!-- Define all scheduling constraints here -->
- Faculty clash rules
- Room clash rules
- Workload limits
- Lunch constraints
- Lab adjacency rules
- First-year rules
- Elective synchronization
- Language slot rules

---

## Interaction Specification

<!-- Define UI interaction behavior -->
When dragging a session:
- Highlight valid slots in green
- Highlight invalid slots in red
- Auto‑snap to nearest valid slot
- Show tooltip explaining conflict

---

## State Architecture Specification

<!-- Define state management structure -->
- Normalized state shape (rooms, faculties, subjects, assignments)
- Reducers / actions for adding, moving, deleting sessions
- Optimistic updates with undo/redo stack
- API contracts for persisting schedule (`POST /api/schedule`, `GET /api/schedule/:id`)

---

The above sections provide a scaffold for further detailed specifications.

