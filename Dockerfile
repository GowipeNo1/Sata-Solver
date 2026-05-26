# 🐳 Production Dockerfile for SATA Timetable Hub
# Combines Node.js (Next.js frontend/API) and Python 3 (Solver Engine) in a single container.

# Use a pre-configured image containing both Python 3.10 and Node.js 20 on Debian Linux
FROM nikolaik/python-nodejs:python3.10-nodejs20-slim

WORKDIR /app

# 1. Install system tools and core PDF/Excel dependencies for the Python solver
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# 2. Copy the Python solver engine and packages
COPY scheduler /app/scheduler
COPY render_project_timetables.py /app/
COPY migrate_excel_to_json.py /app/
COPY start_editor.py /app/

# 3. Copy the timetables directory and data
COPY timetables/timetable_data.json /app/timetables/timetable_data.json
COPY timetables/academic_profile.json /app/timetables/academic_profile.json
COPY timetables/saved_assignments.json /app/timetables/saved_assignments.json

# 4. Copy the Next.js frontend code
COPY timetables/next-app /app/timetables/next-app

# 5. Build the Next.js application
WORKDIR /app/timetables/next-app
RUN npm install
RUN npm run build

# 6. Expose the port (Render/Railway will bind this automatically)
EXPOSE 3000
ENV PORT=3000
ENV NODE_ENV=production

# 7. Start the persistent Next.js production server
CMD ["npm", "start"]
