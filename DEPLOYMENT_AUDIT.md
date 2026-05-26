# SATA Timetable Hub — Production Deployment Audit

This document presents a comprehensive audit of the SATA Timetable Hub architecture, outlining deployment blockers, security risks, resource limits on Render's free tier, and the transition plan to a decoupled, production-grade cloud SaaS platform.

---

## 1. Architectural Auditing & Coupling Analysis

The SATA Timetable Hub project consists of a hybrid Python + JavaScript workspace:
- **Core Engine (Python)**: Solver (OR-Tools CP-SAT) and Exporter/Renderer (ReportLab PDFs/HTML).
- **Interactive Editor (Next.js)**: Drag-and-drop client grid in React.
- **Local Dev Server (Python)**: A basic `http.server` wrapper that serving legacy pages and mocking endpoints.

### Coupling Points:
- The Next.js frontend is heavily coupled to the local filesystem, using Node's `fs` module to read/write JSON files in the parent directory (`../timetable_data.json`, `../academic_profile.json`).
- Next.js executes local Python scripts using `child_process.exec`, which assumes Python and all libraries (OR-Tools, ReportLab, Pandas) are installed on the local system.
- Hardcoded absolute paths are present in Python code (e.g. `f:\Desktop\Sata Solver\...`), which will immediately break on non-Windows cloud containers.

---

## 2. Catalog of Deployment Blockers & Risks

| Blocker ID | Description | Severity | Deployment Risk | Recommended Fix | Refactor Priority |
|---|---|---|---|---|---|
| **B-01** | Next.js relies on local Node `fs/promises` reads/writes for academic profiles and timetable data. | **CRITICAL** | App will crash or fail to load on Vercel due to read-only, ephemeral serverless filesystem. | Abstract data loading and saving behind API endpoints routed to the Render Python backend. | **HIGH** |
| **B-02** | Next.js executes `python render_project_timetables.py` via `child_process.exec`. | **CRITICAL** | Build/runtime failure on Vercel as Python, OR-Tools, and ReportLab are not packaged in the Vercel node container. | Route save actions to the Render API, running the solver and rendering pipelines on the Python server. | **HIGH** |
| **B-03** | Hardcoded Windows absolute paths (`f:\Desktop\Sata Solver\...`) inside `render_project_timetables.py`. | **HIGH** | Pipeline crashes immediately on Linux cloud containers. | Centralize settings using `pathlib.Path` relative paths and environment-based directory configuration. | **HIGH** |
| **B-04** | OR-Tools CP-SAT solver defaults to `num_search_workers = 8`. | **MEDIUM** | Out-Of-Memory (OOM) kills on Render's free tier (512MB RAM cap). | Cap search workers to `2` in production and restrict solver timeouts to `60.0s` via config. | **MEDIUM** |
| **B-05** | Lack of CORS headers on the Python dev backend. | **HIGH** | Cross-Origin Request Blockers (CORS) when Next.js (Vercel) queries Render. | Introduce FastAPI CORSMiddleware configured to accept headers and methods. | **HIGH** |
| **B-06** | Heavy library initialization (ortools, pandas, reportlab) increases startup memory and cold-start times. | **MEDIUM** | Render container timeout or OOM during service boot/cold start. | Implement lazy loading: defer importing heavy optimization modules until their endpoints are called. | **MEDIUM** |

---

## 3. Production Data & API Flow

```
[Vercel Next.js Client]
        ↓  (API Requests - HTTP)
[Render FastAPI Backend]
        ↓  (Storage Provider Abstraction Layer)
[JSONStorageProvider / FuturePostgresProvider]
        ↓  (Safe Subprocess Execution)
[CP-SAT Solver & Renderer Pipeline]
```

### A. API Flow
- **`GET /api/schedule`**: Fetch dynamic schedules.
- **`POST /api/save`**: Commit manual drag-and-drop overrides and run in-process verification.
- **`GET /api/profile` / `POST /api/profile`**: Read/write academic configuration and force optimization re-solve.
- **`GET /api/health`**: Simple live check for monitoring.
- **`GET /timetables/*`**: Serve generated static assets (HTML/PDF/CSV) directly.

### B. Persistence Flow
Data operations are routed through a `StorageProvider` repository interface.
- In **Development/Phase 1 Cloud**: Writes to `/backend/storage/saved_assignments.json`.
- In **Enterprise Cloud**: Interchanges with Supabase/PostgreSQL via `FuturePostgresProvider` without changing solver logic.

---

## 4. Render Free-Tier Optimization Strategy

Render's free tier has strict boundaries (512MB RAM, shared CPU, 15-minute idle spindown). We optimize for this via:
1. **Lazy Loading imports**: Defer `import pandas` and `from ortools.sat.python import cp_model` until the solver execution is explicitly requested. This reduces FastAPI's boot RAM footprint from ~280MB down to ~60MB, preventing boot OOMs.
2. **Solver Worker Throttling**: Hard-cap solver threads to `2` to control CPU spikes and memory allocations during search phases.
3. **Bypass solver on unchanged data**: Keep the check that bypasses CP-SAT solving if `saved_assignments.json` instance count matches graph definitions.
4. **Lightweight FastAPI Setup**: Separate API routers from the core application startup.

---

## 5. Centralized Local and Production Startup

- **Production Cloud**:
  - Frontend: Vercel auto-deploys `timetables/next-app/` with `BACKEND_URL` environment variables pointing to Render.
  - Backend: Render launches `backend/app.py` via Gunicorn with uvicorn workers.
- **Local Fallback**:
  - The Next.js frontend detects the absence of `BACKEND_URL` and routes requests to its local proxy API routes.
  - The local proxy API routes read/write local files and call local python scripts via `child_process.exec` exactly as before, ensuring 100% backward compatibility.
