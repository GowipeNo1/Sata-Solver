# ⚡ SATA Timetable Hub — Comprehensive System Documentation

Welcome to the definitive system reference guide for the **SATA Auto-Scheduler & Interactive Timetable Hub** at SRM University. This document outlines the complete architectural codebase, solver algorithms, UI behaviors, database schemas, and developer operations.

---

## 🗺️ System Architecture & Data Flow

SATA uses a decoupled model-view-controller style architecture that bridges a Google OR-Tools constraint-programming optimizer with a React/Next.js client interface.

```mermaid
graph TD
    A[academic_profile.json] -->|GraphConverter| B[Institutional Event Graph]
    B -->|GraphSolverEngine| C[Google CP-SAT Solver]
    C -->|Solved Assignments| D[saved_assignments.json]
    D -->|render_project_timetables.py| E[timetable_data.json]
    E -->|API Route /api/schedule| F[Next.js Interactive Editor]
    F -->|Drag-and-Drop / DFS Cascade| G[User Rescheduling Workspace]
    G -->|POST /api/save| D
    E -->|Renderer Pipeline| H[HTML & PDF Timetables]
```

### Data Pipeline Sequence
1. **Workload Ingestion**: The system loads academic requirements from `timetables/academic_profile.json`.
2. **Graph Construction**: The `GraphConverter` parses this configuration into an Event Graph (nodes for Cohorts, Instructors, Rooms, Master Events, and Event Instances).
3. **CP-SAT Solution**: If no prior overrides exist, `GraphSolverEngine` builds decision variables and constraint matrices, calling Google OR-Tools. The output is saved to `timetables/saved_assignments.json`.
4. **DTO Projection**: The assignments are converted into views via builders (`SectionProjectionBuilder`, `FacultyProjectionBuilder`, `RoomProjectionBuilder`) and serialized into `timetables/timetable_data.json`.
5. **Interactive UI Loop**: The Next.js editor renders the projected grid. Manually rescheduled slots validate in real-time, recalculating conflicts. On save, changes are sent to `/api/save`, which triggers the pipeline to rebuild all print-ready assets.

---

## 📂 Complete File Directory Layout

*   `f:\Desktop\Sata Solver\`:
    *   `render_project_timetables.py`: Central engine coordinator. Resolves imports, parses inputs, triggers CP-SAT solve, registers canonical assignments, runs validation checks, and saves the output database.
    *   `migrate_excel_to_json.py`: Ingestion utility that reads raw Excel workloads (`Faculty Subject.xlsx.bak`) and writes `academic_profile.json`.
    *   `start_editor.py`: Dev script that starts a SimpleHTTPRequestHandler python server on port `8000` to serve the legacy web editor.
    *   `README.md`: This comprehensive documentation file.
    *   `scheduler/`: Core Python modules:
        *   `domain_models/`: Dataclass models (`graph_models.py`, `models.py`, `institutional_event.py`) representing cohorts, faculties, rooms, and calendar metadata.
        *   `normalization/`: `graph_converter.py` which transforms teachings configuration into graph nodes.
        *   `optimization/`: `graph_solver.py` containing OR-Tools decision variables, constraints, and objective weights.
        *   `occupancy/`: `event_occupancy_index.py` and `event_assignment_pipeline.py` which index all timeslots and check double-booking conflicts.
        *   `rendering/`: `timetable_renderer_new.py` (ReportLab PDF exporter), `projection_builders.py` (view DTOs), `projection_renderer.py` (grid compilers).
        *   `semantic_validation/`: `semantic_validator.py` and `projection_consistency_validator.py` ensuring data integrity.
    *   `timetables/`: Target outputs folder:
        *   `academic_profile.json`: Schema defining subjects, classrooms, faculties, and section workloads.
        *   `saved_assignments.json`: Mapping of `{ instance_id: { start_slot, end_slot, room_id } }` for saved schedules.
        *   `timetable_data.json`: Main frontend compiled database.
        *   `sections/`, `faculty/`, `rooms/`: Subdirectories with target static `.html`, `.pdf`, `.csv`, and `.json` timetables.
    *   `next-app/` (Next.js Application):
        *   `app/editor/page.tsx`: Drag-and-drop React interface.
        *   `app/api/schedule/route.ts`: API serving `timetable_data.json`.
        *   `app/api/save/route.ts`: API endpoint saving moves and running the python rendering script.

---

## ⚙️ Core Modules & Algorithms

### 1. Ingestion & Normalization (`graph_converter.py`)
Translates standard configurations into nodes:
*   **Lecture Pinned Rooms**: LECTURE events are automatically pinned to the cohort's home classroom.
*   **Lab Allocations**: LAB events are assigned decision variables to pick from a shared lab pool.
*   **Elective Parallel Groups**: Subjects belonging to the same `ElectiveGroup` are grouped together, and the converter projects each elective event only onto the specific cohorts that offer it, avoiding duplicate parallel card clutter across other sections.

### 2. CP-SAT Solver Constraints (`graph_solver.py`)
Enforces multi-resource optimization using OR-Tools:
*   **No Overlaps**: AddNoOverlap on the interval variables of faculty, cohorts, and rooms.
*   **Workload Spread**: For any student cohort with $\ge 5$ weekly classes, the solver enforces at least 1 class on every day (Mon-Fri) to prevent completely empty days.
*   **Lunch Block**: Timeslot index 4 is strictly blocked for lunch.
*   **Adjacency Break**: Classes cannot cross morning break bounds.
*   **Y4 Fast-Track Separation**: Decouples 4th-year cohorts from Y1-Y3 calendars because senior semesters run during separate months, allowing resource sharing.
*   **Soft Objectives**: Prime morning hours (P1-P5) are reserved for core high-credit courses; supporting classes (Yoga, library) are pushed to P6-P7.

### 3. PDF Rendering Engine (`timetable_renderer_new.py`)
Custom ReportLab landscapes optimized for print:
*   **Event Card Design System**: Timetable cells are drawn with customized "floating card" tables featuring a thick 3pt left-accent border:
    *   *Theory*: Indigo (`#EEF2FF` bg, `#6366F1` border, `#312E81` text)
    *   *Lab/Practice*: Slate (`#F8FAFC` bg, `#64748B` border, `#0F172A` text)
    *   *Joint*: Violet (`#FAF5FF` bg, `#8B5CF6` border, `#581C87` text)
    *   *Yoga/Namesake*: Emerald (`#F0FDF4` bg, `#10B981` border, `#065F46` text)
    *   *Conflict*: Red (`#FEF2F2` bg, `#EF4444` border, `#991B1B` text)
*   **Slate Header Theme**: Table timings header utilizes a premium dark slate row (`#1E293B`) with white text, and day labels have a soft grey background (`#F1F5F9`).

---

## 🖱️ Next.js Web Editor & DFS Cascade Solver

The React web application at [page.tsx](file:///f:/Desktop/Sata%20Solver/timetables/next-app/app/editor/page.tsx) handles manual rescheduling interactively:

### Real-Time Validation
During drag-and-drop:
*   Target slots check against day boundaries, lunch breaks, and morning splits.
*   The UI highlights target cells in green (valid) or red (conflicting).

### DFS Cascade Relocation Algorithm
When moving a class causes a conflict (e.g. double booking another class), instead of failing, the editor runs a recursive backtracking Depth-First Search:
1.  **Blocker Sync**: Identify the conflict blocker instances (including parallel electives).
2.  **Backtracking search**: Attempt to relocate the blockers to alternate free slots on the same day.
3.  **Cyclic Guard**: Maintain a registry of moved instances to prevent infinite loops.
4.  **Cascade Relocate**: If successful, all changes update atomically in the current assignments state; otherwise, fallback to a single-card swap.

---

## 🛠️ Developer Operations

### Running the Frontend Server
To launch the interactive editor locally:
```bash
cd timetables/next-app
npm run dev
```
Open `http://localhost:3000/editor` in your browser.

### Re-running the Optimizer Pipeline
To force the Python backend to solve constraints and rebuild all PDF reports:
1. (Optional) Delete `timetables/saved_assignments.json` to overwrite manual adjustments.
2. Run the script:
```bash
python render_project_timetables.py
```
This regenerates `timetable_data.json` and updates the static HTML index and PDFs.
