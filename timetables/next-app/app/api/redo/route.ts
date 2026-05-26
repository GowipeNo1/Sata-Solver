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
  if (history.future.length === 0) {
    return NextResponse.json({ success: false, message: "Nothing to redo" });
  }
  const next = history.future.pop();
  history.past.push(next);
  await writeFile(HISTORY_PATH, JSON.stringify(history, null, 2), "utf-8");
  return NextResponse.json({ success: true, redone: next });
}
