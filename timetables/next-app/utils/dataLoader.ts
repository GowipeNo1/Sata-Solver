import { readFile } from "fs/promises";
import fs from "fs";
import path from "path";
import type { TimetableData, AcademicProfile } from "@/types/timetable";

function getDataDir(): string {
  // Try relative to next-app first (local development / building inside subdirectory)
  const relPath = path.join(process.cwd(), "..");
  if (fs.existsSync(path.join(relPath, "timetable_data.json"))) {
    return relPath;
  }
  // Try repository root (Vercel building at root or build worker spawned at root)
  const rootPath = path.join(process.cwd(), "timetables");
  if (fs.existsSync(path.join(rootPath, "timetable_data.json"))) {
    return rootPath;
  }
  // Default fallback
  return relPath;
}

export async function loadTimetableData(): Promise<TimetableData> {
  const backendUrl = process.env.BACKEND_URL;
  if (backendUrl) {
    console.log(`[DataLoader] Fetching timetable data from backend: ${backendUrl}/api/schedule`);
    try {
      const res = await fetch(`${backendUrl}/api/schedule`, { cache: "no-store" });
      if (res.ok) {
        return (await res.json()) as TimetableData;
      }
      console.warn(`[DataLoader] Fetching from backend returned status ${res.status}. Falling back to local filesystem.`);
    } catch (err) {
      console.warn("[DataLoader] Fetching from backend failed. Falling back to local filesystem:", err);
    }
  }

  const dataDir = getDataDir();
  const raw = await readFile(path.join(dataDir, "timetable_data.json"), "utf-8");
  return JSON.parse(raw) as TimetableData;
}

export async function loadAcademicProfile(): Promise<AcademicProfile> {
  const backendUrl = process.env.BACKEND_URL;
  if (backendUrl) {
    console.log(`[DataLoader] Fetching academic profile from backend: ${backendUrl}/api/profile`);
    try {
      const res = await fetch(`${backendUrl}/api/profile`, { cache: "no-store" });
      if (res.ok) {
        return (await res.json()) as AcademicProfile;
      }
      console.warn(`[DataLoader] Fetching from backend returned status ${res.status}. Falling back to local filesystem.`);
    } catch (err) {
      console.warn("[DataLoader] Fetching from backend failed. Falling back to local filesystem:", err);
    }
  }

  const dataDir = getDataDir();
  const raw = await readFile(path.join(dataDir, "academic_profile.json"), "utf-8");
  return JSON.parse(raw) as AcademicProfile;
}
