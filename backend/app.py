import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from backend.config import config
from backend.api.routes import router

app = FastAPI(
    title="SATA Timetable Hub API Backend",
    description="Production-ready FastAPI backend for academic schedule optimization and ReportLab PDF rendering.",
    version="1.0.0"
)

# Configure CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Restrict this to your Vercel domains in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include self-contained API endpoint routes
app.include_router(router)

# Serve generated static assets (HTML, CSV, PDF timetables)
# Ensure the data directory exists before mounting
os.makedirs(config.DATA_DIR, exist_ok=True)
app.mount("/timetables", StaticFiles(directory=config.DATA_DIR, html=True), name="timetables")
