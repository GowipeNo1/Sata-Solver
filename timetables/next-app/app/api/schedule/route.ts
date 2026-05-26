import { NextResponse } from "next/server";
import { readFile, writeFile } from "fs/promises";
import path from "path";

const SCHEDULE_PATH = path.join(process.cwd(), "..", "timetable_data.json");
const ASSIGNMENTS_PATH = path.join(process.cwd(), "..", "saved_assignments.json");

export async function GET() {
  let backendUrl = process.env.BACKEND_URL;
  if (backendUrl) {
    backendUrl = backendUrl.replace(/\/$/, "");
    try {
      const res = await fetch(`${backendUrl}/api/schedule`, { cache: "no-store" });
      if (!res.ok) throw new Error(res.statusText);
      const data = await res.json();
      return NextResponse.json(data);
    } catch (err: unknown) {
      const error = err as Error;
      return NextResponse.json({ error: `Proxy fetch failed: ${error.message}` }, { status: 500 });
    }
  }

  try {
    const data = await readFile(SCHEDULE_PATH, "utf-8");
    return NextResponse.json(JSON.parse(data));
  } catch {
    return NextResponse.json({ error: "Could not read timetable data" }, { status: 500 });
  }
}

export async function POST(request: Request) {
  let backendUrl = process.env.BACKEND_URL;
  if (backendUrl) {
    backendUrl = backendUrl.replace(/\/$/, "");
    try {
      const body = await request.json();
      const res = await fetch(`${backendUrl}/api/schedule`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body)
      });
      if (!res.ok) throw new Error(res.statusText);
      const data = await res.json();
      return NextResponse.json(data);
    } catch (err: unknown) {
      const error = err as Error;
      return NextResponse.json({ error: `Proxy post failed: ${error.message}` }, { status: 500 });
    }
  }

  try {
    const body = await request.json(); // expects { moves: [...] }
    const assignments = await readFile(ASSIGNMENTS_PATH, "utf-8").catch(() => "{}");
    const current = JSON.parse(assignments);
    const updated = { ...current, pendingMoves: body.moves ?? [] };
    await writeFile(ASSIGNMENTS_PATH, JSON.stringify(updated, null, 2), "utf-8");
    return NextResponse.json({ success: true, applied: body.moves?.length ?? 0 });
  } catch {
    return NextResponse.json({ error: "Could not process rescheduling request" }, { status: 500 });
  }
}
