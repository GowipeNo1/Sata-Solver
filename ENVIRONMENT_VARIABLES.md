# SATA Timetable Hub — Environment Variables Reference

This document catalogs all environment variables used by the frontend and backend services in local development and production.

---

## 1. Frontend Environment Variables (Next.js)

Configure these in Vercel settings or in `timetables/next-app/.env.local` for local testing.

| Variable Name | Required | Default Value | Description |
|---|---|---|---|
| `BACKEND_URL` | Yes (Cloud) | *None* | Base URL of the deployed Render FastAPI backend (e.g. `https://sata-timetable-backend.onrender.com`). Do not append a trailing slash. If left undefined, Next.js falls back to local file reads and subprocess execution. |

---

## 2. Backend Environment Variables (FastAPI)

Configure these in Render dashboard settings or in a local `.env` file.

| Variable Name | Required | Default Value | Description |
|---|---|---|---|
| `PORT` | No | `8000` | Port on which the FastAPI application will run. Render sets this dynamically in production. |
| `HOST` | No | `0.0.0.0` | Host interface binder. Bind to `0.0.0.0` in cloud environments. |
| `DATA_DIR` | No | `timetables/` (dir relative) | Folder location where timetable and profile JSONs are read and written. |
| `EXCEL_PATH` | No | `Faculty Subject (1) (1).xlsx` | Location of the initial SRM workloads spreadsheet. |
| `SOLVER_TIMEOUT` | No | `60.0` | Time limit in seconds for the CP-SAT engine optimization solver. |
| `SOLVER_WORKERS` | No | `2` | Number of concurrent worker threads allocated to OR-Tools solver. Cap to `2` on 512MB RAM free instances to avoid container crash. |
| `STORAGE_PROVIDER` | No | `json` | Storage engine choice. Set to `json` for file persistence or `postgres` for database. |
| `DATABASE_URL` | No | *None* | PostgreSQL Connection DSN URL (e.g. `postgresql://user:pass@host:5432/dbname`) required when `STORAGE_PROVIDER` is set to `postgres`. |
