import type { Metadata } from "next";
import { loadAcademicProfile } from "@/utils/dataLoader";

export const metadata: Metadata = { title: "Room Directory" };

const typeIcon: Record<string, string> = {
  LECTURE_HALL: "🏛️",
  LABORATORY: "💻",
};
const typeLabel: Record<string, string> = {
  LECTURE_HALL: "Lecture Hall",
  LABORATORY: "Lab",
};

export default async function RoomsPage() {
  const profile = await loadAcademicProfile();
  const rooms = profile.rooms;

  const halls = rooms.filter((r) => r.type === "LECTURE_HALL");
  const labs = rooms.filter((r) => r.type === "LABORATORY");

  return (
    <main style={{ width: "100%", maxWidth: "1200px", margin: "0 auto", padding: "2.5rem 1.5rem", flex: 1 }}>
      <div className="animate-fade-in" style={{ marginBottom: "2rem" }}>
        <h2 style={{ fontSize: "1.75rem", fontWeight: 800, color: "var(--text-heading)", marginBottom: "0.4rem" }}>
          Room Directory
        </h2>
        <p style={{ color: "var(--text-muted)" }}>
          {halls.length} lecture halls · {labs.length} labs · Building: Vadapalani
        </p>
      </div>

      {/* Lecture Halls */}
      <p style={{ fontSize: "0.72rem", textTransform: "uppercase", letterSpacing: "0.1em", color: "var(--text-muted)", fontWeight: 600, marginBottom: "1rem" }}>
        {typeLabel.LECTURE_HALL}s
      </p>
      <div
        style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(220px, 1fr))", gap: "1rem", marginBottom: "2rem" }}
      >
        {halls.map((r, i) => (
          <div
            key={r.room_id}
            className={`card animate-slide-up stagger-${Math.min((i % 5) + 1, 5)}`}
            style={{ padding: "1.25rem" }}
          >
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", marginBottom: "0.75rem" }}>
              <div style={{ fontSize: "1.6rem" }}>{typeIcon.LECTURE_HALL}</div>
              <span className="badge badge-primary" style={{ fontSize: "0.7rem" }}>
                Cap: {r.capacity}
              </span>
            </div>
            <div style={{ fontWeight: 700, fontSize: "1rem", color: "var(--text-heading)" }}>{r.room_id}</div>
            <div style={{ fontSize: "0.78rem", color: "var(--text-muted)", marginTop: "0.2rem" }}>{r.name}</div>
          </div>
        ))}
      </div>

      {/* Labs */}
      <p style={{ fontSize: "0.72rem", textTransform: "uppercase", letterSpacing: "0.1em", color: "var(--text-muted)", fontWeight: 600, marginBottom: "1rem" }}>
        Computer {typeLabel.LABORATORY}s
      </p>
      <div
        style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(220px, 1fr))", gap: "1rem" }}
      >
        {labs.map((r, i) => (
          <div
            key={r.room_id}
            className={`card animate-slide-up stagger-${Math.min((i % 5) + 1, 5)}`}
            style={{ padding: "1.25rem" }}
          >
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", marginBottom: "0.75rem" }}>
              <div style={{ fontSize: "1.6rem" }}>{typeIcon.LABORATORY}</div>
              <span className="badge badge-primary" style={{ fontSize: "0.7rem" }}>
                Cap: {r.capacity}
              </span>
            </div>
            <div style={{ fontWeight: 700, fontSize: "1rem", color: "var(--text-heading)" }}>{r.room_id}</div>
            <div style={{ fontSize: "0.78rem", color: "var(--text-muted)", marginTop: "0.2rem" }}>{r.name}</div>
          </div>
        ))}
      </div>
    </main>
  );
}
