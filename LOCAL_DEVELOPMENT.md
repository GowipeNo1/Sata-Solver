# SATA Timetable Hub — Local Development Guide

This guide details how to install, configure, run, and test the SATA Timetable Hub locally on your workstation.

---

## 1. Prerequisites
- **Python**: 3.11 or 3.12 (Pydantic, OR-Tools, and ReportLab must compile successfully).
- **Node.js**: 18+ (for Next.js frontend compilation).

---

## 2. Python Backend Installation

From the project root directory, set up a virtual environment and install dependencies:

```bash
# Create virtual environment
python -m venv venv

# Activate on Windows
venv\Scripts\activate

# Activate on macOS/Linux
source venv/bin/activate

# Install requirements
pip install -r requirements.txt
```

---

## 3. Direct Command Line Solves

You can run the solver and ReportLab rendering engine directly from the command line:

```bash
# Run solver optimizer and rebuild HTML/PDF/CSV timetables
python render_project_timetables.py
```

This script:
1. Loads the academic workload profile from `/timetables/academic_profile.json` (or falls back to the Excel workloads spreadsheet if JSON does not exist).
2. Converts parameters into an Event Graph.
3. Checks `/timetables/saved_assignments.json` for saved manual overrides.
4. Spawns the Google OR-Tools CP-SAT solver if assignments are missing/changed.
5. Performs semantic collision verification.
6. Regenerates PDF/HTML/CSV schedules under `/timetables/` directories.

---

## 4. Run the Full Stack Locally

To run the interactive timetable editor with drag-and-drop support:

### Step A: Run the Backend Service
You can start the FastAPI web backend on port 8000:

```bash
# Start backend server
python -m uvicorn backend.app:app --port 8000 --reload
```

Alternatively, you can run the legacy start script:
```bash
python start_editor.py
```

### Step B: Run the Next.js Frontend
In a separate terminal, navigate to the frontend directory and start the dev server:

```bash
cd timetables/next-app

# Install Node dependencies
npm install

# Start Next.js dev server
npm run dev
```

Open your browser to `http://localhost:3000/editor`.

> [!NOTE]
> Since no `BACKEND_URL` is configured in your local environment, Next.js automatically operates in **Local Standalone Mode**, writing files directly to your local disk and executing python pipelines locally. No cloud configuration is needed!

---

## 5. Running Verification Tests

Run the regression testing suite to verify all constraints and renderer behaviors:

```bash
# Run pytest regressions
python -m pytest tests
```
All 22 tests must pass successfully.
