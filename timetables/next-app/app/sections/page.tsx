import type { Metadata } from "next";
import Link from "next/link";
import { loadTimetableData, loadAcademicProfile } from "@/utils/dataLoader";
import { countConflicts } from "@/types/timetable";

export const metadata: Metadata = { title: "Section Profiles" };

// Helper to resolve years grouping
function getYearInfo(label: string, key: string) {
  const normLabel = label.toLowerCase();
  const normKey = key.toLowerCase();
  
  if (normLabel.startsWith("i year") || normKey.startsWith("y1") || normKey.includes("year-1") || normKey.includes("year1")) {
    return { sortKey: 1, title: "I Year", subtitle: "Freshman Cohorts", color: "#818cf8", emoji: "🌱" };
  }
  if (normLabel.startsWith("ii year") || normKey.startsWith("y2") || normKey.includes("year-2") || normKey.includes("year2")) {
    return { sortKey: 2, title: "II Year", subtitle: "Sophomore Cohorts", color: "#38bdf8", emoji: "🌿" };
  }
  if (normLabel.startsWith("iii year") || normKey.startsWith("y3") || normKey.includes("year-3") || normKey.includes("year3")) {
    return { sortKey: 3, title: "III Year", subtitle: "Junior Cohorts", color: "#fb923c", emoji: "🌳" };
  }
  if (normLabel.startsWith("iv year") || normKey.startsWith("y4") || normKey.includes("year-4") || normKey.includes("year4")) {
    return { sortKey: 4, title: "IV Year", subtitle: "Senior Cohorts", color: "#e879f9", emoji: "🎓" };
  }
  return { sortKey: 5, title: "General Cohorts", subtitle: "Other Student Sections", color: "#a78bfa", emoji: "📁" };
}

export default async function SectionsPage() {
  const [ttData, profile] = await Promise.all([
    loadTimetableData(),
    loadAcademicProfile(),
  ]);

  const sections = Object.entries(ttData.sections);
  const roomMap = new Map(profile.rooms.map((r) => [r.room_id, r]));

  // Group sections by year
  const groups: Record<string, { title: string; subtitle: string; sortKey: number; color: string; emoji: string; list: typeof sections }> = {};

  sections.forEach(([key, sec]) => {
    const info = getYearInfo(sec.label, key);
    if (!groups[info.title]) {
      groups[info.title] = {
        title: info.title,
        subtitle: info.subtitle,
        sortKey: info.sortKey,
        color: info.color,
        emoji: info.emoji,
        list: [],
      };
    }
    groups[info.title].list.push([key, sec]);
  });

  const sortedGroups = Object.values(groups).sort((a, b) => a.sortKey - b.sortKey);

  return (
    <main style={{ width: "100%", maxWidth: "1200px", margin: "0 auto", padding: "2.5rem 1.5rem", flex: 1 }}>
      {/* Scope CSS for details summary and custom animations */}
      <style
        dangerouslySetInnerHTML={{
          __html: `
            .year-details {
              background: rgba(22, 27, 34, 0.45);
              border: 1px solid var(--border-color);
              border-radius: var(--radius-lg);
              margin-bottom: 1.5rem;
              overflow: hidden;
              box-shadow: var(--shadow-sm);
              transition: border-color 0.25s ease, box-shadow 0.25s ease;
            }
            .year-details:hover {
              border-color: rgba(129, 140, 248, 0.25);
            }
            .year-details[open] {
              border-color: rgba(129, 140, 248, 0.4);
              box-shadow: 0 4px 20px rgba(0, 0, 0, 0.2);
            }
            .year-summary {
              padding: 1.25rem 1.75rem;
              display: flex;
              align-items: center;
              justify-content: space-between;
              cursor: pointer;
              user-select: none;
              background: rgba(30, 41, 59, 0.25);
              transition: background 0.25s ease;
              list-style: none;
            }
            .year-summary::-webkit-details-marker {
              display: none;
            }
            .year-summary:hover {
              background: rgba(129, 140, 248, 0.08);
            }
            .year-details[open] .year-summary {
              border-bottom: 1px solid var(--border-color);
              background: rgba(30, 41, 59, 0.4);
            }
            .arrow-icon {
              transition: transform 0.25s cubic-bezier(0.4, 0, 0.2, 1);
              color: var(--text-muted);
            }
            .year-details[open] .arrow-icon {
              transform: rotate(90deg);
              color: var(--primary);
            }
            .section-card {
              display: block;
              padding: 1.35rem;
              text-decoration: none;
              color: inherit;
              background: rgba(22, 27, 34, 0.4);
              border: 1px solid var(--border-color);
              border-radius: var(--radius-md);
              transition: transform 0.25s cubic-bezier(0.4, 0, 0.2, 1), border-color 0.25s ease, box-shadow 0.25s ease;
            }
            .section-card:hover {
              transform: translateY(-4px) scale(1.008);
              border-color: rgba(129, 140, 248, 0.4);
              box-shadow: 0 10px 20px rgba(0, 0, 0, 0.35);
              background: rgba(22, 27, 34, 0.65);
            }
          `,
        }}
      />

      <div className="animate-fade-in" style={{ marginBottom: "2.5rem" }}>
        <h2 style={{ fontSize: "1.75rem", fontWeight: 800, color: "var(--text-heading)", marginBottom: "0.4rem" }}>
          Section Profiles
        </h2>
        <p style={{ color: "var(--text-muted)", fontSize: "0.9rem" }}>
          Select an academic year folder to expand, then select any cohort class to view its active schedule.
        </p>
      </div>

      <div style={{ display: "flex", flexDirection: "column" }}>
        {sortedGroups.map((group, gIdx) => {
          const totalGroupConflicts = group.list.reduce((acc, [, sec]) => acc + countConflicts(sec), 0);
          
          return (
            <details
              key={group.title}
              className="year-details animate-slide-up"
              style={{ animationDelay: `${gIdx * 0.08}s` }}
              open={gIdx === 0} // Open the first year accordion folder by default
            >
              <summary className="year-summary">
                <div style={{ display: "flex", alignItems: "center", gap: "1rem" }}>
                  <div
                    style={{
                      width: "42px",
                      height: "42px",
                      borderRadius: "var(--radius-md)",
                      background: `${group.color}15`,
                      border: `1px solid ${group.color}35`,
                      display: "flex",
                      alignItems: "center",
                      justifyContent: "center",
                      fontSize: "1.2rem",
                    }}
                  >
                    {group.emoji}
                  </div>
                  <div>
                    <h3 style={{ fontSize: "1.1rem", fontWeight: 800, color: "var(--text-heading)", margin: 0, display: "flex", alignItems: "center", gap: "0.6rem" }}>
                      {group.title}
                      <span style={{ fontSize: "0.75rem", color: "var(--text-muted)", fontWeight: 400 }}>({group.subtitle})</span>
                    </h3>
                    <div style={{ fontSize: "0.75rem", color: "var(--text-muted)", marginTop: "0.15rem" }}>
                      {group.list.length} active class sections
                      {totalGroupConflicts > 0 && (
                        <span style={{ color: "var(--danger)", marginLeft: "0.5rem", fontWeight: 600 }}>
                          ⚠️ {totalGroupConflicts} total conflict{totalGroupConflicts > 1 ? "s" : ""}
                        </span>
                      )}
                    </div>
                  </div>
                </div>
                
                <div style={{ display: "flex", alignItems: "center", gap: "1rem" }}>
                  <span className="badge" style={{ background: "rgba(255, 255, 255, 0.05)", border: "1px solid var(--border-color)", fontSize: "0.75rem", fontWeight: 600, padding: "0.25rem 0.6rem" }}>
                    Expand
                  </span>
                  <div className="arrow-icon" style={{ fontSize: "1rem", fontWeight: 700 }}>▶</div>
                </div>
              </summary>

              {/* Accordion Expanded Content */}
              <div style={{ padding: "1.75rem", background: "rgba(10, 12, 16, 0.2)" }}>
                <div className="card-grid" style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(280px, 1fr))", gap: "1.25rem" }}>
                  {group.list.map(([key, sec]) => {
                    const conflicts = countConflicts(sec);
                    const isStable = sec.dto.view_status === "PROJECTIONS_STABLE";
                    const statusColor = isStable ? "var(--success)" : conflicts > 0 ? "var(--danger)" : "var(--warning)";
                    const statusLabel = isStable ? "Stable" : conflicts > 0 ? `${conflicts} Conflict${conflicts > 1 ? "s" : ""}` : sec.dto.view_status;

                    const room = roomMap.get(sec.home_room);
                    const roomIcon = room?.type === "LABORATORY" ? "💻" : "🏛️";

                    return (
                      <Link
                        key={key}
                        href={`/sections/${sec.safe_id}`}
                        className="section-card"
                      >
                        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", marginBottom: "1rem" }}>
                          <div>
                            <div style={{ fontSize: "0.95rem", fontWeight: 800, color: "var(--text-heading)", marginBottom: "0.2rem" }}>
                              {sec.label.split("·")[2]?.trim() || sec.label}
                            </div>
                            <div style={{ fontSize: "0.72rem", color: "var(--text-muted)", letterSpacing: "0.02em" }}>
                              {key}
                            </div>
                          </div>
                          <span
                            className="badge"
                            style={{
                              background: `${statusColor}12`,
                              color: statusColor,
                              border: `1px solid ${statusColor}35`,
                              fontSize: "0.68rem",
                              fontWeight: 600,
                              whiteSpace: "nowrap",
                            }}
                          >
                            {statusLabel}
                          </span>
                        </div>
                        
                        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", borderTop: "1px solid rgba(255, 255, 255, 0.05)", paddingTop: "0.85rem" }}>
                          <div style={{ display: "flex", gap: "0.3rem", flexDirection: "column" }}>
                            <span style={{ fontSize: "1.1rem", fontWeight: 800, color: "var(--primary)", lineHeight: 1 }}>
                              {sec.dto.total_active_periods}
                            </span>
                            <span style={{ fontSize: "0.65rem", color: "var(--text-muted)", fontWeight: 500, textTransform: "uppercase" }}>Periods</span>
                          </div>
                          
                          <span className="badge badge-primary" style={{ fontSize: "0.72rem", fontWeight: 600, display: "flex", alignItems: "center", gap: "0.3rem", padding: "0.25rem 0.55rem" }}>
                            <span>{roomIcon}</span>
                            <span>{sec.home_room}</span>
                          </span>

                          {conflicts > 0 && (
                            <div style={{ display: "flex", gap: "0.3rem", flexDirection: "column", alignItems: "flex-end" }}>
                              <span style={{ fontSize: "1.1rem", fontWeight: 800, color: "var(--danger)", lineHeight: 1 }}>
                                {conflicts}
                              </span>
                              <span style={{ fontSize: "0.65rem", color: "var(--text-muted)", fontWeight: 500, textTransform: "uppercase" }}>Conflicts</span>
                            </div>
                          )}
                        </div>
                      </Link>
                    );
                  })}
                </div>
              </div>
            </details>
          );
        })}
      </div>
    </main>
  );
}
