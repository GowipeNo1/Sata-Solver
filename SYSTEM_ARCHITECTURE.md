# SATA Timetable Hub — System Architecture

This document describes the decoupled, SaaS-ready architecture designed for the SATA Timetable Hub.

---

## 1. High-Level Flow Diagram

```mermaid
graph TD
    User([End User])
    
    subgraph Vercel_Edge [Vercel Edge Network]
        NextJS[Next.js Frontend SSR/Client]
        Proxy[Next.js Rewrite Proxy]
    end
    
    subgraph Render_Cloud [Render Web Service]
        FastAPI[FastAPI Backend Server]
        CPSolver[CP-SAT Optimization Engine]
        Renderer[ReportLab Renderer]
        Filesystem[(Local JSON Storage)]
    end
    
    User -->|Views App| NextJS
    NextJS -->|Server Side Fetch| FastAPI
    User -->|Clicks PDF/HTML Timetable| Proxy
    Proxy -->|Proxies Requests| FastAPI
    FastAPI -->|Reads/Writes| Filesystem
    FastAPI -->|Triggers Pipeline| CPSolver
    CPSolver -->|Calculates Layout| Renderer
    Renderer -->|Writes Static HTML/PDF/CSV| Filesystem
```

---

## 2. Component Breakdown

### A. Next.js Frontend (Vercel)
- React client-side framework performing user interface rendering, drag-and-drop scheduling grid, and visual conflict calculations.
- API routes act as proxy endpoints:
  - If `BACKEND_URL` is set, they pipe the requests directly to Render.
  - If running locally without `BACKEND_URL`, they run python scripts directly via `child_process.exec`, ensuring zero-setup local execution.
- Next.js `rewrites` transparently forward static download requests (`/timetables/...`) to the Python server.

### B. FastAPI Backend Server (Render)
- Exposes REST endpoints for Next.js to fetch state and execute timetable saves.
- Handles static file serving for generated files (HTML, PDF, and CSV).
- Spawns the optimization engine and rendering pipeline inside a safe subprocess to isolate thread lifecycles and avoid memory fragmentation.

### C. CP-SAT Solver & ReportLab Renderer (Python Core)
- Google OR-Tools CP-SAT logic: Solves complex multi-integer timetabling equations under strict SRM institutional constraints (such as Period 1 filling requirements and resource bounds).
- ReportLab Engine: Compiles optimized state into professional, single-page landscape PDF files with left-accented event cards matching the design system of the editor.

### D. Repository Service Layer (Storage)
- Abstracted database operations into `StorageProvider`.
- Currently uses `JSONStorageProvider` to perform thread-safe file operations.
- Outlines the schema and SQL updates in `FuturePostgresProvider`, preparing the codebase for easy migration to Supabase/PostgreSQL without modifying solver or rendering logic.
