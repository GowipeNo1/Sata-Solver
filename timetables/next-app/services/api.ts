// ── API service layer ─────────────────────────────────────────────────────
// In production, these would call the Python backend. For now, they return
// the Zustand store data directly as a fallback.

const BASE_URL = (process.env.NEXT_PUBLIC_API_URL || "").replace(/\/$/, "") || (typeof window !== "undefined"
  ? `http://localhost:${localStorage.getItem("sata_port") ?? "5000"}`
  : "http://localhost:5000");

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE_URL}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!res.ok) throw new Error(`API ${res.status}: ${res.statusText}`);
  return res.json();
}

export const api = {
  getProfile:  ()      => request("/api/profile"),
  saveProfile: (data: unknown) =>
    request("/api/profile", { method: "POST", body: JSON.stringify(data) }),

  getSchedule: ()      => request("/api/schedule"),
  postMoves:   (moves: unknown) =>
    request("/api/schedule", { method: "POST", body: JSON.stringify(moves) }),

  undo: () => request("/api/undo", { method: "POST" }),
  redo: () => request("/api/redo", { method: "POST" }),
};
