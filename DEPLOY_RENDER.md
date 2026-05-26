# SATA Timetable Hub — Render Deployment Guide

This guide explains how to deploy the Python FastAPI backend service to **Render** using the free tier.

---

## Prerequisite Repository Setup
Ensure your GitHub repository has the following files in the root directory:
- `backend/app.py` — FastAPI application.
- `backend/services/storage.py` — Storage abstraction service.
- `scheduler/` — Timetabling logic.
- `render_project_timetables.py` — Timetable compiler.
- `requirements.txt` — Python backend packages.
- `runtime.txt` — Specifies `python-3.11.10`.
- `render.yaml` — Blueprint deployment schema.

---

## Option 1: Blueprint Deployment (Recommended)
1. Go to the [Render Dashboard](https://dashboard.render.com/).
2. Click **New +** and select **Blueprint**.
3. Connect your GitHub repository.
4. Render will automatically read `render.yaml` and configure the web service:
   - **Name**: `sata-timetable-backend`
   - **Environment**: Python
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `gunicorn backend.app:app -w 2 -k uvicorn.workers.UvicornWorker -b 0.0.0.0:$PORT`
5. Click **Apply** to start building and deploying.

---

## Option 2: Manual Deployment
If you prefer configuring it manually via the Render UI:
1. Click **New +** and select **Web Service**.
2. Connect your GitHub repository.
3. Configure the following parameters:
   - **Name**: `sata-timetable-backend`
   - **Runtime**: `Python`
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `gunicorn backend.app:app -w 2 -k uvicorn.workers.UvicornWorker -b 0.0.0.0:$PORT`
4. Under **Advanced**, add the following environment variables:
   - `PORT` = `8000` (or leave empty to let Render assign dynamically)
   - `SOLVER_TIMEOUT` = `60.0`
   - `SOLVER_WORKERS` = `2`
   - `STORAGE_PROVIDER` = `json`
5. Click **Create Web Service**.

---

## Free-Tier Considerations & Cold-Starts
- **Memory Safety (512MB RAM Limit)**: OR-Tools CP-SAT is highly optimized, but running many worker threads will cause out-of-memory errors on Render's free tier. We cap search workers to `SOLVER_WORKERS = 2` to prevent container crashes.
- **Solver Time Limit**: We cap the solver to `SOLVER_TIMEOUT = 60.0` seconds. This is more than sufficient for the SRM Vadapalani campus workload and prevents hanging operations.
- **Cold-Start Delay**: Render Free Tier services spin down after 15 minutes of inactivity. The first API request from Vercel after an idle period can take 50–90 seconds to wake up the server.

---

## Verifying Deployment
Once the deployment build completes, copy your Render service URL (e.g. `https://sata-timetable-backend.onrender.com`).
Test the health check in your browser:
- `https://your-service.onrender.com/api/health`
Expected output:
```json
{
  "status": "healthy",
  "environment": "production",
  "storage": "json",
  "solver": {
    "timeout": 60.0,
    "workers": 2
  }
}
```
