import { readFile } from "fs/promises";
import path from "path";
import type { TimetableData, AcademicProfile } from "@/types/timetable";

// Paths are relative to the next-app directory (cwd at build time)
const DATA_DIR = path.join(process.cwd(), "..");

export async function loadTimetableData(): Promise<TimetableData> {
  const backendUrl = process.env.BACKEND_URL;
  if (backendUrl) {
    console.log(`[DataLoader] Fetching timetable data from backend: ${backendUrl}/api/schedule`);
    const res = await fetch(`${backendUrl}/api/schedule`, { cache: "no-store" });
    if (!res.ok) {
      throw new Error(`Failed to fetch timetable data: ${res.statusText}`);
    }
    return (await res.json()) as TimetableData;
  }

  const raw = await readFile(path.join(DATA_DIR, "timetable_data.json"), "utf-8");
  return JSON.parse(raw) as TimetableData;
}

export async function loadAcademicProfile(): Promise<AcademicProfile> {
  const backendUrl = process.env.BACKEND_URL;
  if (backendUrl) {
    console.log(`[DataLoader] Fetching academic profile from backend: ${backendUrl}/api/profile`);
    const res = await fetch(`${backendUrl}/api/profile`, { cache: "no-store" });
    if (!res.ok) {
      throw new Error(`Failed to fetch academic profile: ${res.statusText}`);
    }
    return (await res.json()) as AcademicProfile;
  }

  const raw = await readFile(path.join(DATA_DIR, "academic_profile.json"), "utf-8");
  return JSON.parse(raw) as AcademicProfile;
}
