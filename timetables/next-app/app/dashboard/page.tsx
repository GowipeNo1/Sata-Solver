import type { Metadata } from "next";
import { loadTimetableData, loadAcademicProfile } from "@/utils/dataLoader";
import { countConflicts } from "@/types/timetable";
import Link from "next/link";

export const metadata: Metadata = { title: "Dashboard" };

export default async function DashboardPage() {
  const [ttData, profile] = await Promise.all([
    loadTimetableData(),
    loadAcademicProfile(),
  ]);

  const sections = Object.entries(ttData.sections);
  const totalSections = sections.length;
  const totalRooms = profile.rooms.length;
  const totalFaculty = profile.faculties.length;
  const totalConflicts = sections.reduce(
    (acc, [, sec]) => acc + countConflicts(sec),
    0
  );
  const totalPeriods = sections.reduce(
    (acc, [, sec]) => acc + sec.dto.total_active_periods,
    0
  );

  const stats = [
    { label: "Sections", value: totalSections, icon: "📁", color: "#818cf8" },
    { label: "Faculty", value: totalFaculty, icon: "👨‍🏫", color: "#38bdf8" },
    { label: "Rooms", value: totalRooms, icon: "🏫", color: "#4ade80" },
    { label: "Total Periods", value: totalPeriods, icon: "🕐", color: "#fb923c" },
    { label: "Conflicts", value: totalConflicts, icon: "⚠️", color: totalConflicts > 0 ? "#f85149" : "#4ade80" },
  ];

  // Recent sections (first 8)
  const recentSections = sections.slice(0, 8);
  const roomMap = new Map(profile.rooms.map((r) => [r.room_id, r]));

  return (
    <main style={{ width: "100%", maxWidth: "1200px", margin: "0 auto", padding: "2.5rem 1.5rem", flex: 1 }}>
      <div className="animate-fade-in" style={{ marginBottom: "2rem" }}>
        <h2 style={{ fontSize: "1.75rem", fontWeight: 800, color: "var(--text-heading)", marginBottom: "0.3rem" }}>
          Dashboard
        </h2>
        <p style={{ color: "var(--text-muted)" }}>
          {profile.academic_year} · {profile.semester_type} Semester ·{" "}
          {profile.calendar.days_per_week} days/week · {profile.calendar.periods_per_day} periods/day
        </p>
      </div>

      {/* Stats */}
      <div
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(auto-fill, minmax(200px, 1fr))",
          gap: "1rem",
          marginBottom: "2rem",
        }}
      >
        {stats.map((s, i) => (
          <div
            key={s.label}
            className={`card animate-slide-up stagger-${Math.min(i + 1, 5)}`}
            style={{ padding: "1.4rem", display: "flex", alignItems: "center", gap: "1rem" }}
          >
            <div
              style={{
                width: 46, height: 46, borderRadius: "var(--radius-md)",
                background: `${s.color}18`, border: `1px solid ${s.color}40`,
                display: "flex", alignItems: "center", justifyContent: "center",
                fontSize: "1.3rem", flexShrink: 0,
              }}
            >
              {s.icon}
            </div>
            <div>
              <div style={{ fontSize: "1.6rem", fontWeight: 800, color: s.color, lineHeight: 1 }}>
                {s.value.toLocaleString()}
              </div>
              <div style={{ fontSize: "0.8rem", color: "var(--text-muted)", marginTop: "0.2rem" }}>
                {s.label}
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* Section summary table */}
      <div className="card animate-slide-up" style={{ padding: "1.75rem" }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "1.25rem" }}>
          <h3 style={{ fontWeight: 700, color: "var(--text-heading)" }}>Section Overview</h3>
          <Link href="/sections" className="btn btn-ghost" style={{ fontSize: "0.8rem", padding: "0.35rem 0.75rem", textDecoration: "none" }}>
            View all →
          </Link>
        </div>
        <table style={{ width: "100%", borderCollapse: "collapse", fontSize: "0.85rem" }}>
          <thead>
            <tr style={{ borderBottom: "1px solid var(--border-color)" }}>
              {["Section", "Label", "Home Room", "Periods", "Status", "Conflicts"].map((h) => (
                <th key={h} style={{ padding: "0.5rem 0.75rem", textAlign: "left", fontSize: "0.73rem", textTransform: "uppercase", letterSpacing: "0.06em", color: "var(--text-muted)", fontWeight: 600 }}>
                  {h}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {recentSections.map(([key, sec]) => {
              const conflicts = countConflicts(sec);
              const statusColor =
                sec.dto.view_status === "PROJECTIONS_STABLE"
                  ? "var(--success)"
                  : "var(--warning)";
              return (
                <tr key={key} style={{ borderBottom: "1px solid var(--border-color)" }}>
                  <td style={{ padding: "0.65rem 0.75rem" }}>
                    <Link
                      href={`/sections/${sec.safe_id}`}
                      style={{ color: "var(--primary)", fontWeight: 600, textDecoration: "none", fontSize: "0.8rem" }}
                    >
                      {key}
                    </Link>
                  </td>
                  <td style={{ padding: "0.65rem 0.75rem", color: "var(--text-main)", maxWidth: "220px" }}>
                    <span style={{ fontSize: "0.8rem" }}>{sec.label}</span>
                  </td>
                  <td style={{ padding: "0.65rem 0.75rem" }}>
                    <span className="badge badge-primary" style={{ fontSize: "0.72rem" }}>
                      {roomMap.get(sec.home_room)?.type === "LABORATORY" ? "💻" : "🏛️"} {sec.home_room}
                    </span>
                  </td>
                  <td style={{ padding: "0.65rem 0.75rem", color: "var(--text-heading)", fontWeight: 600 }}>
                    {sec.dto.total_active_periods}
                  </td>
                  <td style={{ padding: "0.65rem 0.75rem" }}>
                    <span
                      className="badge"
                      style={{
                        background: `${statusColor}18`,
                        color: statusColor,
                        border: `1px solid ${statusColor}40`,
                        fontSize: "0.7rem",
                      }}
                    >
                      {sec.dto.view_status === "PROJECTIONS_STABLE" ? "✓ Stable" : sec.dto.view_status}
                    </span>
                  </td>
                  <td style={{ padding: "0.65rem 0.75rem" }}>
                    {conflicts > 0 ? (
                      <span className="badge badge-danger">{conflicts}</span>
                    ) : (
                      <span className="badge badge-success">None</span>
                    )}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
        {sections.length > 8 && (
          <p style={{ marginTop: "0.75rem", fontSize: "0.78rem", color: "var(--text-muted)", textAlign: "center" }}>
            Showing 8 of {sections.length} sections ·{" "}
            <Link href="/sections" style={{ color: "var(--primary)", textDecoration: "none" }}>
              View all
            </Link>
          </p>
        )}
      </div>
    </main>
  );
}
