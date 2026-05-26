import { NextResponse } from "next/server";
import { readFile, writeFile } from "fs/promises";
import path from "path";

const HISTORY_PATH = path.join(process.cwd(), "..", "undo_history.json");

async function readHistory(): Promise<{ past: unknown[]; future: unknown[] }> {
  try {
    const raw = await readFile(HISTORY_PATH, "utf-8");
    return JSON.parse(raw);
  } catch {
    return { past: [], future: [] };
  }
}

export async function POST() {
  const history = await readHistory();
  if (history.past.length === 0) {
    return NextResponse.json({ success: false, message: "Nothing to undo" });
  }
  const last = history.past.pop();
  history.future.push(last);
  await writeFile(HISTORY_PATH, JSON.stringify(history, null, 2), "utf-8");
  return NextResponse.json({ success: true, undone: last });
}
