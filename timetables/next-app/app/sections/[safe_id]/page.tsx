import type { Metadata } from "next";
import { notFound } from "next/navigation";
import Link from "next/link";
import { loadTimetableData, loadAcademicProfile } from "@/utils/dataLoader";
import {
  buildGrid,
  periodToTime,
  countConflicts,
  DAYS,
} from "@/types/timetable";

interface Props {
  params: Promise<{ safe_id: string }>;
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { safe_id } = await params;
  return { title: `Section ${safe_id}` };
}

const courseColors = [
  "#818cf8", "#38bdf8", "#4ade80", "#fb923c", "#e879f9",
  "#fbbf24", "#f87171", "#34d399", "#60a5fa", "#a78bfa",
];

export default async function SectionDetailPage({ params }: Props) {
  const { safe_id } = await params;
  const [ttData, profile] = await Promise.all([
    loadTimetableData(),
    loadAcademicProfile(),
  ]);

  // Find section by safe_id
  const entry = Object.entries(ttData.sections).find(
    ([, sec]) => sec.safe_id === safe_id
  );
  if (!entry) notFound();

  const [sectionKey, section] = entry;
  const { days_per_week, periods_per_day, lunch_period_index } = profile.calendar;
  const grid = buildGrid(section.dto.grid_data, periods_per_day, days_per_week);
  const conflicts = countConflicts(section);

  // Build a color map per course code
  const courseCodes = [
    ...new Set(
      Object.values(section.dto.grid_data)
        .flat()
        .map((e) => e.course_code)
    ),
  ];
  const colorMap: Record<string, string> = {};
  courseCodes.forEach((code, i) => {
    colorMap[code] = courseColors[i % courseColors.length];
  });

  const room = profile.rooms.find((r) => r.room_id === section.home_room);
  const roomIcon = room?.type === "LABORATORY" ? "💻" : "🏛️";

  return (
    <main style={{ width: "100%", maxWidth: "1400px", margin: "0 auto", padding: "2rem 1.5rem", flex: 1 }}>
      {/* Header */}
      <div className="animate-fade-in" style={{ marginBottom: "1.5rem" }}>
        <div style={{ display: "flex", alignItems: "center", gap: "0.75rem", marginBottom: "0.5rem" }}>
          <Link href="/sections" style={{ color: "var(--text-muted)", textDecoration: "none", fontSize: "0.85rem" }}>
            ← Sections
          </Link>
        </div>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", flexWrap: "wrap", gap: "1rem" }}>
          <div>
            <h2 style={{ fontSize: "1.6rem", fontWeight: 800, color: "var(--text-heading)", marginBottom: "0.2rem" }}>
              {section.label}
            </h2>
            <div style={{ display: "flex", gap: "0.75rem", flexWrap: "wrap" }}>
              <span className="badge badge-primary">{roomIcon} {section.home_room}</span>
              <span className="badge badge-success">{section.dto.total_active_periods} periods scheduled</span>
              {conflicts > 0 && (
                <span className="badge badge-danger">⚠ {conflicts} conflict{conflicts > 1 ? "s" : ""}</span>
              )}
              <span
                className="badge"
                style={{
                  background: "rgba(63,185,80,0.12)",
                  color: "var(--success)",
                  border: "1px solid rgba(63,185,80,0.3)",
                }}
              >
                {section.dto.view_status === "PROJECTIONS_STABLE" ? "✓ Stable" : section.dto.view_status}
              </span>
            </div>
          </div>
          <div style={{ display: "flex", gap: "0.5rem" }}>
            <a
              href={`/timetables/${section.files.html}`}
              className="btn btn-ghost"
              style={{ fontSize: "0.82rem", padding: "0.4rem 0.9rem", textDecoration: "none" }}
            >
              HTML ↗
            </a>
            <a
              href={`/timetables/${section.files.csv}`}
              className="btn btn-ghost"
              style={{ fontSize: "0.82rem", padding: "0.4rem 0.9rem", textDecoration: "none" }}
            >
              CSV ↗
            </a>
          </div>
        </div>
      </div>

      {/* Timetable grid */}
      <div className="card animate-slide-up" style={{ padding: "1.5rem", overflowX: "auto" }}>
        <h3 style={{ fontWeight: 700, color: "var(--text-heading)", marginBottom: "1rem" }}>
          Weekly Timetable — {sectionKey}
        </h3>

        <table
          style={{
            width: "100%",
            borderCollapse: "collapse",
            minWidth: "700px",
            fontSize: "0.75rem",
          }}
        >
          <thead>
            <tr>
              <th
                style={{
                  padding: "0.5rem 0.75rem",
                  background: "var(--bg-muted)",
                  border: "1px solid var(--border-color)",
                  color: "var(--text-muted)",
                  fontWeight: 600,
                  width: "72px",
                  fontSize: "0.7rem",
                }}
              >
                Time
              </th>
              {DAYS.slice(0, days_per_week).map((day) => (
                <th
                  key={day}
                  style={{
                    padding: "0.5rem 0.75rem",
                    background: "var(--bg-muted)",
                    border: "1px solid var(--border-color)",
                    color: "var(--text-heading)",
                    fontWeight: 700,
                    textAlign: "center",
                  }}
                >
                  {day}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {Array.from({ length: periods_per_day }, (_, period) => {
              const isLunch = period === lunch_period_index;
              return (
                <tr key={period}>
                  {/* Time label */}
                  <td
                    style={{
                      padding: "0.5rem 0.75rem",
                      background: "var(--bg-muted)",
                      border: "1px solid var(--border-color)",
                      color: "var(--text-muted)",
                      fontWeight: 600,
                      whiteSpace: "nowrap",
                      verticalAlign: "middle",
                    }}
                  >
                    {periodToTime(period)}
                  </td>

                  {/* Day cells */}
                  {Array.from({ length: days_per_week }, (_, day) => {
                    if (isLunch) {
                      return (
                        <td
                          key={day}
                          style={{
                            padding: "0.5rem",
                            border: "1px solid var(--border-color)",
                            background: "rgba(251,146,60,0.06)",
                            textAlign: "center",
                            color: "#fb923c",
                            fontWeight: 600,
                            fontSize: "0.72rem",
                          }}
                        >
                          🍽 Lunch
                        </td>
                      );
                    }

                    const events = grid[day]?.[period];
                    if (!events || events.length === 0) {
                      return (
                        <td
                          key={day}
                          style={{
                            padding: "0.5rem",
                            border: "1px solid var(--border-color)",
                            background: "transparent",
                            minHeight: "48px",
                          }}
                        />
                      );
                    }

                    // Multiple events in same slot = elective group
                    return (
                      <td
                        key={day}
                        style={{
                          padding: "0.35rem",
                          border: "1px solid var(--border-color)",
                          verticalAlign: "top",
                        }}
                      >
                        {events.map((evt) => {
                          const color = colorMap[evt.course_code] ?? "#818cf8";
                          return (
                            <div
                              key={evt.event_id}
                              title={`${evt.course_name}\nRoom: ${evt.room_assigned}\nFaculty: ${evt.instructors.join(", ")}`}
                              style={{
                                background: evt.conflict
                                  ? "rgba(248,81,73,0.15)"
                                  : `${color}18`,
                                borderLeft: `3px solid ${evt.conflict ? "var(--danger)" : color}`,
                                borderRadius: "4px",
                                padding: "0.3rem 0.5rem",
                                marginBottom: "0.2rem",
                                cursor: "default",
                              }}
                            >
                              <div
                                style={{
                                  fontWeight: 700,
                                  color: evt.conflict ? "var(--danger)" : color,
                                  fontSize: "0.7rem",
                                  lineHeight: 1.2,
                                }}
                              >
                                {evt.course_code}
                              </div>
                              <div
                                style={{
                                  color: "var(--text-muted)",
                                  fontSize: "0.65rem",
                                  overflow: "hidden",
                                  textOverflow: "ellipsis",
                                  whiteSpace: "nowrap",
                                  maxWidth: "120px",
                                }}
                              >
                                {evt.room_assigned}
                              </div>
                              {evt.conflict && (
                                <div style={{ fontSize: "0.6rem", color: "var(--danger)", marginTop: "0.1rem" }}>
                                  ⚠ Conflict
                                </div>
                              )}
                            </div>
                          );
                        })}
                      </td>
                    );
                  })}
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      {/* Course legend */}
      <div className="card animate-slide-up stagger-2" style={{ padding: "1.5rem", marginTop: "1.25rem" }}>
        <h3 style={{ fontWeight: 700, color: "var(--text-heading)", marginBottom: "1rem" }}>
          Course Legend
        </h3>
        <div style={{ display: "flex", flexWrap: "wrap", gap: "0.6rem" }}>
          {courseCodes.map((code) => {
            const color = colorMap[code];
            const allEvents = Object.values(section.dto.grid_data).flat();
            const evt = allEvents.find((e) => e.course_code === code);
            return (
              <div
                key={code}
                style={{
                  display: "flex",
                  alignItems: "center",
                  gap: "0.5rem",
                  padding: "0.4rem 0.75rem",
                  background: `${color}12`,
                  border: `1px solid ${color}40`,
                  borderRadius: "var(--radius-md)",
                  fontSize: "0.78rem",
                }}
              >
                <div
                  style={{
                    width: 10,
                    height: 10,
                    borderRadius: "2px",
                    background: color,
                    flexShrink: 0,
                  }}
                />
                <span style={{ fontWeight: 700, color }}>{code}</span>
                <span style={{ color: "var(--text-muted)" }}>
                  {evt?.course_name ?? ""}
                </span>
              </div>
            );
          })}
        </div>
      </div>
    </main>
  );
}
