import type { Metadata } from "next";
import { loadAcademicProfile } from "@/utils/dataLoader";

export const metadata: Metadata = { title: "Workload Setup" };

export default async function SetupPage() {
  const profile = await loadAcademicProfile();
  const { calendar, rooms, subjects, faculties } = profile;

  return (
    <main style={{ width: "100%", maxWidth: "1100px", margin: "0 auto", padding: "2.5rem 1.5rem", flex: 1 }}>
      <div className="animate-fade-in" style={{ marginBottom: "2rem" }}>
        <h2 style={{ fontSize: "1.75rem", fontWeight: 800, color: "var(--text-heading)", marginBottom: "0.4rem" }}>
          Workload Setup
        </h2>
        <p style={{ color: "var(--text-muted)" }}>
          Academic profile for {profile.academic_year} · {profile.semester_type} Semester
        </p>
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "1.5rem" }}>
        {/* Academic Parameters */}
        <div className="card animate-slide-up stagger-1" style={{ padding: "1.75rem" }}>
          <h3 style={{ fontWeight: 700, color: "var(--text-heading)", marginBottom: "1.25rem" }}>
            ⚙️ Academic Parameters
          </h3>
          {[
            { label: "Academic Year", value: profile.academic_year },
            { label: "Semester Type", value: profile.semester_type },
            { label: "Days per Week", value: `${calendar.days_per_week} days` },
            { label: "Periods per Day", value: `${calendar.periods_per_day} periods` },
            { label: "Lunch Period Index", value: `Period ${calendar.lunch_period_index + 1} (index ${calendar.lunch_period_index})` },
            { label: "Total Rooms", value: rooms.length },
            { label: "Total Subjects", value: subjects.length },
            { label: "Total Faculty", value: faculties.length },
          ].map((f) => (
            <div
              key={f.label}
              style={{
                display: "flex",
                justifyContent: "space-between",
                alignItems: "center",
                padding: "0.6rem 0",
                borderBottom: "1px solid var(--border-color)",
              }}
            >
              <span style={{ fontSize: "0.85rem", color: "var(--text-muted)" }}>{f.label}</span>
              <span style={{ fontSize: "0.9rem", fontWeight: 600, color: "var(--text-heading)" }}>{f.value}</span>
            </div>
          ))}
        </div>

        {/* Subject list */}
        <div className="card animate-slide-up stagger-2" style={{ padding: "1.75rem", overflowY: "auto", maxHeight: "520px" }}>
          <h3 style={{ fontWeight: 700, color: "var(--text-heading)", marginBottom: "1.25rem" }}>
            📚 Subjects ({subjects.length})
          </h3>
          <div style={{ display: "flex", flexDirection: "column", gap: "0.5rem" }}>
            {subjects.map((s) => {
              const typeColor =
                s.type === "LAB"
                  ? "#38bdf8"
                  : s.type === "JOINT"
                  ? "#818cf8"
                  : "#4ade80";
              return (
                <div
                  key={s.course_code}
                  style={{
                    display: "flex",
                    alignItems: "center",
                    gap: "0.75rem",
                    padding: "0.6rem 0.85rem",
                    background: "var(--bg-muted)",
                    borderRadius: "var(--radius-md)",
                    border: "1px solid var(--border-color)",
                  }}
                >
                  <span
                    style={{
                      fontSize: "0.68rem",
                      fontWeight: 700,
                      color: typeColor,
                      background: `${typeColor}18`,
                      padding: "0.15rem 0.45rem",
                      borderRadius: "99px",
                      whiteSpace: "nowrap",
                    }}
                  >
                    {s.type}
                  </span>
                  <div style={{ flex: 1, minWidth: 0 }}>
                    <div style={{ fontSize: "0.8rem", fontWeight: 600, color: "var(--text-heading)", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                      {s.course_name}
                    </div>
                    <div style={{ fontSize: "0.7rem", color: "var(--text-muted)" }}>{s.course_code}</div>
                  </div>
                  <span className="badge badge-primary" style={{ fontSize: "0.68rem", whiteSpace: "nowrap" }}>
                    {s.weekly_hours}h/wk
                  </span>
                </div>
              );
            })}
          </div>
        </div>

        {/* Faculty table */}
        <div className="card animate-slide-up stagger-3" style={{ padding: "1.75rem", gridColumn: "1 / -1", overflowX: "auto" }}>
          <h3 style={{ fontWeight: 700, color: "var(--text-heading)", marginBottom: "1.25rem" }}>
            👨‍🏫 Faculty ({faculties.length})
          </h3>
          <table style={{ width: "100%", borderCollapse: "collapse", fontSize: "0.83rem" }}>
            <thead>
              <tr style={{ borderBottom: "1px solid var(--border-color)" }}>
                {["#", "Name", "Department"].map((h) => (
                  <th key={h} style={{ padding: "0.45rem 0.75rem", textAlign: "left", fontSize: "0.72rem", textTransform: "uppercase", letterSpacing: "0.06em", color: "var(--text-muted)", fontWeight: 600 }}>
                    {h}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {faculties.map((f, i) => (
                <tr key={f.faculty_id} style={{ borderBottom: "1px solid var(--border-color)" }}>
                  <td style={{ padding: "0.55rem 0.75rem", color: "var(--text-muted)", fontSize: "0.75rem" }}>{i + 1}</td>
                  <td style={{ padding: "0.55rem 0.75rem", color: "var(--text-heading)", fontWeight: 500 }}>{f.name}</td>
                  <td style={{ padding: "0.55rem 0.75rem" }}>
                    <span className="badge badge-primary" style={{ fontSize: "0.68rem" }}>{f.department}</span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </main>
  );
}
