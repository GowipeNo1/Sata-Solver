# UI Specification for SATA Timetable System

## 1. Routes
- `/` → Home page (`home.html`)
- `/dashboard` → Overview of sections, faculty, rooms (`index.html`)
- `/editor` → Interactive timetable editor (`editor.html`)
- `/setup` → Workload and academic profile setup (`setup.html`)

## 2. Components
| Component | Purpose | Location |
|-----------|---------|----------|
| **Header** | Branding, navigation links | `components/header.html` |
| **Hero** | Welcome banner on home page | `components/hero.html` |
| **CardGrid** | Grid of cards for sections/faculty/rooms | `components/card-grid.html` |
| **HomePage** | Landing page with hero and card grid | `home.html` |
| **TimetableTable** | Editable grid for sessions | `components/timetable-table.html` |
| **StatsPanel** | Shows section info (hours, status) | `components/stats-panel.html` |
| **ToastContainer** | Global notifications | `components/toast.html` |
| **ConflictPopover** | Inline conflict details | `components/conflict-popover.html` |

## 3. State Structure (normalized)
```json
{
  "rooms": { "room_id": { "room_id", "name", "type", "capacity" } },
  "faculties": { "faculty_id": { "faculty_id", "name", "department" } },
  "subjects": { "course_code": { "course_code", "course_name", "type", "weekly_hours" } },
  "cohorts": { "cohort_id": { "cohort_id", "year", "branch", "section", "home_room_id" } },
  "assignments": { "instance_id": { "instance_id", "cohort_id", "course_code", "room_id", "slots": [1,2,3], "faculty_ids": [] } },
  "ui": {
    "selectedCohort": null,
    "draggingInstance": null,
    "pendingMoves": []
  }
}
```

## 4. Styling System
- CSS variables defined in `:root` (see `editor.html`): `--bg-color`, `--card-bg`, `--border-color`, `--text-main`, `--primary`, etc.
- Dark mode is default; light themes can be toggled by switching the CSS variable set.
- Utility classes: `.btn`, `.card`, `.grid-cell`, `.toast` with smooth transitions.
- All components use the same design tokens for consistency.

## 5. Responsiveness
- Mobile breakpoint at **700 px** – switches card grid to single column, collapses sidebars.
- Flex layouts ensure the editor workspace fills remaining height.
- Media queries adjust font‑sizes and paddings.

## 6. Accessibility
- All interactive elements have `role` and `aria‑label` attributes.
- Keyboard navigation support: Tab order, Arrow keys for moving focus within the grid.
- Color contrast meets WCAG AA (dark background with bright accent colors).
- Tooltips provide additional context for screen‑readers.

## 7. API Contracts
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/profile` | `GET` | Fetch the current `academic_profile.json`.
| `/api/profile` | `POST` | Save updates to the academic profile.
| `/api/schedule` | `GET` | Retrieve the generated timetable (`timetable_data.json`).
| `/api/schedule` | `POST` | Submit a rescheduling request (list of moves).
| `/api/undo` | `POST` | Undo the last move.
| `/api/redo` | `POST` | Redo an undone move.

## 8. Folder Structure
```
/timetables/
│   index.html        # Dashboard
│   editor.html       # Interactive editor
│   home.html         # New landing page
│   setup.html        # Academic profile UI
│   ui.md             # (this file)
│   academic_profile.json
│   timetable_data.json
│   saved_assignments.json
│   server_port.txt
│
├─ components/        # Reusable HTML snippets
├─ faculty/           # Faculty detail pages (HTML)
├─ rooms/             # Room detail pages (HTML)
├─ sections/          # Section detail pages (HTML)
└─ tests/            # Jest / Playwright tests
```

## 9. Testing Setup
- **Unit tests** (`tests/unit/`) for reducers and utility functions using **Jest**.
- **Integration tests** (`tests/integration/`) with **Playwright** to verify drag‑and‑drop, conflict highlighting, and API interactions.
- **E2E flow** (`tests/e2e/`) that loads the home page, navigates to the editor, performs a move, saves, and checks the persisted schedule.

---
### References
- See `academic_profile_specification.md` for detailed **Constraint System**, **Interaction**, and **State Architecture** specifications used by the UI.

*End of UI specification.*
