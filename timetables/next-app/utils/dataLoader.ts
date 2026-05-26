import { readFile } from "fs/promises";
import fs from "fs";
import path from "path";
import type { TimetableData, AcademicProfile } from "@/types/timetable";

function getDataDir(): string {
  // 1. Try local dev parent directory (so local edits to SRM schedule/timetables/timetable_data.json are reflected instantly)
  const parentPath = path.join(process.cwd(), "..");
  if (fs.existsSync(path.join(parentPath, "timetable_data.json"))) {
    return parentPath;
  }

  // 2. Try nested parent directory relative to project root (in case process.cwd() is the repository root)
  const repoRootPath = path.join(process.cwd(), "timetables");
  if (fs.existsSync(path.join(repoRootPath, "timetable_data.json"))) {
    return repoRootPath;
  }

  // 3. Fallback to sandboxed directory inside the Next.js app (for Vercel build-time isolation)
  const sandboxedPath = path.join(process.cwd(), "fallback_data");
  if (fs.existsSync(path.join(sandboxedPath, "timetable_data.json"))) {
    return sandboxedPath;
  }

  // 4. Fallback in case process.cwd() is the repo root but folder is sandboxed
  const sandboxedRepoRootPath = path.join(process.cwd(), "timetables", "next-app", "fallback_data");
  if (fs.existsSync(path.join(sandboxedRepoRootPath, "timetable_data.json"))) {
    return sandboxedRepoRootPath;
  }

  // Final fallback
  return parentPath;
}

export async function loadTimetableData(): Promise<TimetableData> {
  let backendUrl = process.env.BACKEND_URL;
  if (backendUrl) {
    backendUrl = backendUrl.replace(/\/$/, "");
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
  let backendUrl = process.env.BACKEND_URL;
  if (backendUrl) {
    backendUrl = backendUrl.replace(/\/$/, "");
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
