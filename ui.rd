# UI Requirements Document (ui.rd)

## 1. Overview
The Sata Solver project currently serves a plain‑HTML timetable editor (`editor.html`, `setup.html`, `index.html`).  We will replace these with the modern front‑end UI originally built for the **Attendance SRM** project (a Next.js/React TypeScript application).  This document captures the functional and non‑functional requirements for that migration.

## 2. Scope
- **Source UI**: `F:\Desktop\Attendance SRM\ui` (contains `src`, `public`, `.next`, configuration files).
- **Target location**: `F:\Desktop\Sata Solver\ui_new` (new folder inside the Sata Solver repository).
- **Integration point**: `start_editor.py` HTTP server must serve the built static assets and forward any API calls (`/api/...`) to the existing Python backend.

## 3. Functional Requirements
| ID | Requirement | Description |
|----|-------------|-------------|
| FR‑001 | Serve the UI entry point | HTTP GET `/` returns the built `index.html` from the UI bundle.
| FR‑002 | Route to editor page | `/editor` (or `/timetable`) loads the React route that provides the interactive timetable grid.
| FR‑003 | Route to setup page | `/setup` displays the workload/catalog configuration UI.
| FR‑004 | Authentication (optional) | If the source UI includes a login page, preserve the `/login` route and forward credentials to the existing Python auth endpoint (or stub it if not used).
| FR‑005 | API compatibility | All AJAX calls made by the React UI (`/api/profile`, `/api/save`, etc.) must continue to work with the current Python handlers.
| FR‑006 | Asset handling | Images, fonts, and static files from `public/` must be served correctly with correct MIME types.
| FR‑007 | Fallback for client‑side routing | Requests for unknown paths should return `index.html` to enable SPA routing.

## 4. Non‑Functional Requirements
| ID | Requirement | Target |
|----|-------------|--------|
| NFR‑001 | Performance | Page load < 2 s on a typical broadband connection.
| NFR‑002 | Responsiveness | UI must be fully functional on desktop (≥ 1024 px) and tablets (≥ 768 px).
| NFR‑003 | Accessibility | Use semantic HTML, ARIA labels, color contrast ≥ 4.5:1.
| NFR‑004 | Theming | Preserve existing dark‑mode toggle from Attendance SRM.
| NFR‑005 | Security | Serve over HTTPS when deployed; sanitize any user‑generated input.
| NFR‑006 | Maintainability | Keep the UI codebase separate (`ui_new/`) and version‑controlled.

## 5. Dependencies
- **Node.js** (≥ 20) and **npm** for building the UI.
- **Python 3.11+** for the backend server.
- Existing `package.json` and `next.config.ts` from Attendance SRM.

## 6. Migration Steps
1. **Create target folder** `F:\Desktop\Sata Solver\ui_new`.
2. **Copy** the entire `ui` directory from Attendance SRM into `ui_new`.
3. **Install** Node dependencies inside `ui_new` (`npm ci`).
4. **Build** the production bundle (`npm run build`).
5. **Update** `start_editor.py`:
   - Add static‑file serving for `ui_new/.next/standalone` and `ui_new/public`.
   - Implement fallback to `index.html` for SPA routes.
6. **Test** by running `python -u start_editor.py` and visiting `http://localhost:<port>`.
7. **Remove** the old plain‑HTML files if the new UI is approved.

## 7. Acceptance Criteria
- All UI pages load without 404 errors.
- Timetable generation, editing, and saving work as before.
- No regression in existing API functionality.
- Visual style matches the original Attendance SRM design (fonts, colors, animations).
- Documentation (`ui.rd`) is up‑to‑date and committed to the repo.

## 8. Glossary
- **SPA** – Single‑Page Application.
- **SSR** – Server‑Side Rendering (used by Next.js during build).
- **API** – Application Programming Interface provided by the Python backend.

---
*Generated on 2026‑05‑26 by Antigravity IDE*
