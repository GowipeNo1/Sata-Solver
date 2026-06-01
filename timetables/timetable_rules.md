# Institutional Timetable Generation Rules & Specifications
### SRM University · SATA Timetable Hub

This document defines the comprehensive set of institutional constraints, calendar rules, resource collision criteria, and priority-resolution algorithms that govern the timetable generation and interactive rescheduling engine for the SRM University SATA Timetable system.

---

## 📅 1. Temporal & Calendar Constraints

The academic calendar runs on a **5-day week** (Monday to Friday) with **8 periods per day** (P1 to P8). The week consists of 40 discrete timeslots indexed from `0` to `39`.

### 1.1 Day Boundary Constraint
*   **Rule:** Every class instance (both theory lectures and continuous laboratory sessions) must be scheduled entirely within the bounds of a single calendar day.
*   **Validation:** Rescheduling is blocked if the slots occupied by a class cross day boundaries (e.g., slot `7` on Monday to slot `8` on Tuesday).

### 1.2 Morning Break Continuity
*   **Rule:** A morning break is scheduled daily between Period 2 and Period 3.
*   **Constraint:** Continuous class blocks (such as 3-hour Laboratories or 2-hour Joint lectures) must not cross this break. They must be scheduled either entirely before the break (Periods 1–2) or entirely after the break (Periods 3–8).
*   **Validation:** Rescheduling is rejected if a multi-period event crosses the P2–P3 boundary.

### 1.3 Lunch Break Block
*   **Rule:** Period 5 (slot index `4` of every day) is designated as the institutional Lunch Break.
*   **Constraint:** No class assignments are permitted during Period 5 for any cohort, faculty, or room.
*   **Validation:** Period 5 is a hard-blocked slot in the editor grid and solver. Rescheduling a class onto Period 5 triggers a hard validation block.

### 1.4 First-Hour Enrollment Guard (P1 Requirement)
*   **Rule:** Period 1 (P1, 8:00 - 8:50 AM) of every day (Monday to Friday) must be filled with a class for every student cohort. Leaving the first hour of a day empty or free is not permitted.
*   **Validation:**
    *   **Drag Warning:** If you drag a class away from a P1 slot and no other class (e.g. parallel elective) remains in that slot, the editor logs a warning: `⚠️ Rescheduling leaves Period 1 (first hour) empty on {DayName}`.
    *   **Sidebar Diagnostic:** The **Section Statistics** panel dynamically tracks this. If P1 is blank on any day, an alert is rendered: `⚠️ First Hour (P1) is Empty on: {DayNames}`.

---

## 🏛️ 2. Resource Collision & Overlap Rules

Timetable generation enforces zero double-bookings across three critical dimensions. The backend pipeline executes atomic transactions: any overlap results in an immediate rollback of the batch commit.

### 2.1 Student Cohort (Section) Overlap
*   **Rule:** A student cohort section cannot be scheduled for more than one class event at any given timeslot.
*   **Exceptions:** Parallel electives (where students are split into different courses at the same hour) do not collide.

### 2.2 Faculty (Instructor) Overlap
*   **Rule:** An instructor cannot be scheduled to teach more than one class event at any given timeslot.
*   **Validation:** Flags an immediate double-booking if an instructor ID is assigned to multiple active events at the same slot.

### 2.3 Spatial Room Overlap
*   **Rule:** An academic room cannot be occupied by more than one class event at any given timeslot.
*   **Exceptions:** Parallel electives sharing a large designated multi-batch lecture room.

---

## ⚡ 3. Electives & Joint Synced Classes

To handle complex enrollment structures, specific classes are linked and must be scheduled in perfect synchronization.

### 3.1 Joint Lectures
*   **Rule:** Classes where multiple cohort sections meet in a single room with a shared instructor must remain in absolute lockstep.
*   **Syncing:** Rescheduling a joint class for one cohort automatically moves it for all other participating cohorts, preserving timeslots and rooms.

### 3.2 Parallel Electives
*   **Rule:** Elective baskets (e.g., German, French, and Japanese running in parallel) are grouped.
*   **Syncing:** Rescheduling one elective in the basket automatically relocates all other electives in that basket across all participating sections, keeping them synchronized at the new slot.

---

## 🧠 4. Interactive Conflict Resolution & User Priority

When rescheduling classes in the editor, the system employs advanced automated solvers to accommodate the user's manual adjustments as the absolute, frozen priority constraint.

### 4.1 Drag-and-Drop Visual Color Coding
*   **Valid Slots:** Green dashed borders indicate slots that pass all hard calendar constraints.
*   **Conflict Slots:** Red dashed borders indicate slots that violate constraints or cause resource overlaps.

### 4.2 Global Backtracking DFS Cascade Resolver
*   **Rule:** Moving a card triggers a localized TypeScript translation of the Python DFS solver.
*   **Manual Move Lock:** The class manually dragged by the user (`primaryLead`) is **permanently frozen** at its target slot. It is completely protected from being rescheduled by the solver.
*   **Cascade Relocation:** The solver evaluates all other conflicting classes, recursively backtracking to auto-relocate blockers to open slots globally, navigating around the user's frozen priority class.

### 4.3 Saved-Conflict Prioritization (Save-Retry Loop)
*   **Rule:** When you click **Save Changes**, if the Python solver backend reports a collision between two classes (the high-priority manual change and an unmodified class already there):
    *   The system audits the `pendingMoves` history stack to identify which class you manually rescheduled.
    *   Your manually rescheduled class is locked at its new target slot.
    *   The unmodified conflicting class is automatically displaced to a free slot on the same day.
    *   The system retries saving atomically, ensuring your priority changes are successfully committed to the database.

---

## 🎨 5. Spatial Room Coding & Year Folder System

### 5.1 Room Type Coding System
To ensure immediate visual clarity of resource constraints, rooms are mapped using dynamic emoji badges:
*   `🏛️` **Lecture Halls:** Designated for theoretical lectures.
*   `💻` **Laboratories:** Designated for computer labs, workshops, and practical work.

### 5.2 Year-Group Folder Directory
Section profiles are organized in a clean collapsable accordion system by their academic years:
*   **🌱 I Year** (Freshman Cohorts)
*   **🌿 II Year** (Sophomore Cohorts)
*   **🌳 III Year** (Junior Cohorts)
*   **🎓 IV Year** (Senior Cohorts)
*   Folders collapse and expand dynamically with smooth arrow-icon (`▶` / `▼`) rotations, allowing you to easily browse and enter a class timetable schedule.

### 5.3 Concurrent Fourth-Year (7th Semester) Timetabling
*   **Rule:** The 4th Year student cohorts attend classes concurrently (at the same time) as all other cohorts (Years 1–3, M.Tech).
*   **Concurrent Resource Allocation:** To prevent physical-world resource collisions, all faculty members and shared laboratory rooms (`LAB-1` to `LAB-8`) are treated as concurrent resources. A faculty member or lab room cannot be double-booked across any year group (including Year 4) at any timeslot.
*   **Classroom Separation:** Year 1 and Year 4 sections share the same classroom room names (e.g., `BW202` and `BW202_Y4`). Since both cohorts require full workloads, they are allocated to separate physical classrooms/shifts (modeled as separate room entities in the solver), but they strictly respect the concurrent faculty and shared lab restrictions.
*   **Validation:** Both the backend CP-SAT optimizer and the validation engine strictly enforce concurrent no-overlap rules for faculty and shared rooms across all cohorts.


