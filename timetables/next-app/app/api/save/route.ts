import { NextResponse } from "next/server";
import { writeFile } from "fs/promises";
import { exec } from "child_process";
import path from "path";

const ASSIGNMENTS_PATH = path.join(process.cwd(), "..", "saved_assignments.json");
const PIPELINE_SCRIPT_PATH = path.join(process.cwd(), "..", "..", "render_project_timetables.py");
const PIPELINE_CWD = path.join(process.cwd(), "..", "..");

export async function POST(request: Request): Promise<Response> {
  let backendUrl = process.env.BACKEND_URL;
  if (backendUrl) {
    backendUrl = backendUrl.replace(/\/$/, "");
    try {
      const assignments = await request.json();
      console.log(`[API/SAVE] Proxying save request to backend: ${backendUrl}/api/save`);
      const res = await fetch(`${backendUrl}/api/save`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(assignments)
      });
      const data = await res.json();
      return NextResponse.json(data, { status: res.status });
    } catch (err: unknown) {
      const error = err as Error;
      console.error(`[API/SAVE ERROR] Error proxying save request: ${error.message}`);
      return NextResponse.json({ status: "error", message: error.message }, { status: 500 });
    }
  }

  try {
    const assignments = await request.json();

    // 1. Write the new assignments to disk
    await writeFile(ASSIGNMENTS_PATH, JSON.stringify(assignments, null, 2), "utf-8");
    console.log("[API/SAVE] Saved assignments to disk. Running pipeline to regenerate files...");

    // 2. Execute render_project_timetables.py
    return new Promise<Response>((resolve) => {
      // Use "python" command to run the script
      exec(
        `python "${PIPELINE_SCRIPT_PATH}"`,
        { cwd: PIPELINE_CWD },
        (error, stdout, stderr) => {
          if (!error) {
            console.log("[API/SAVE] Pipeline executed successfully.");
            resolve(NextResponse.json({ status: "success" }));
          } else {
            const output = stderr || stdout || "";
            console.error(`[API/SAVE ERROR] Pipeline failed with exit code ${error.code}.\nOutput: ${output}`);

            // Parse PipelineCommitError to extract conflicting instance IDs
            let conflictInstances: string[] = [];
            const conflictMatch = output.match(/between event '([^']+)' and event '([^']+)'/);
            if (conflictMatch) {
              conflictInstances = [conflictMatch[1], conflictMatch[2]];
            }

            // Extract slot number if present
            let conflictSlot: number | null = null;
            const slotMatch = output.match(/double booked at slot (\d+)/);
            if (slotMatch) {
              conflictSlot = parseInt(slotMatch[1], 10);
            }

            resolve(
              NextResponse.json(
                {
                  status: "error",
                  message: "Pipeline generation failed.",
                  details: output,
                  conflict_instances: conflictInstances,
                  conflict_slot: conflictSlot,
                },
                { status: 500 }
              )
            );
          }
        }
      );
    });
  } catch (err: unknown) {
    const error = err as Error;
    console.error(`[API/SAVE ERROR] Error processing save request: ${error.message}`);
    return NextResponse.json({ status: "error", message: error.message }, { status: 500 });
  }
}
