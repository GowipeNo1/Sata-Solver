import { NextResponse } from "next/server";
import { readFile, writeFile } from "fs/promises";
import path from "path";

const PROFILE_PATH = path.join(process.cwd(), "..", "academic_profile.json");

export async function GET() {
  let backendUrl = process.env.BACKEND_URL;
  if (backendUrl) {
    backendUrl = backendUrl.replace(/\/$/, "");
    try {
      const res = await fetch(`${backendUrl}/api/profile`, { cache: "no-store" });
      if (!res.ok) throw new Error(res.statusText);
      const data = await res.json();
      return NextResponse.json(data);
    } catch (err: unknown) {
      const error = err as Error;
      return NextResponse.json({ error: `Proxy profile get failed: ${error.message}` }, { status: 500 });
    }
  }

  try {
    const data = await readFile(PROFILE_PATH, "utf-8");
    return NextResponse.json(JSON.parse(data));
  } catch {
    return NextResponse.json({ error: "Could not read academic profile" }, { status: 500 });
  }
}

export async function POST(request: Request) {
  let backendUrl = process.env.BACKEND_URL;
  if (backendUrl) {
    backendUrl = backendUrl.replace(/\/$/, "");
    try {
      const body = await request.json();
      const res = await fetch(`${backendUrl}/api/profile`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body)
      });
      const data = await res.json();
      return NextResponse.json(data, { status: res.status });
    } catch (err: unknown) {
      const error = err as Error;
      return NextResponse.json({ error: `Proxy profile post failed: ${error.message}` }, { status: 500 });
    }
  }

  try {
    const body = await request.json();
    await writeFile(PROFILE_PATH, JSON.stringify(body, null, 2), "utf-8");
    return NextResponse.json({ success: true });
  } catch {
    return NextResponse.json({ error: "Could not save academic profile" }, { status: 500 });
  }
}
