import Link from "next/link";
import { loadTimetableData, loadAcademicProfile } from "@/utils/dataLoader";
import { countConflicts } from "@/types/timetable";

export default async function HomePage() {
  const [ttData, profile] = await Promise.all([
    loadTimetableData(),
    loadAcademicProfile(),
  ]);

  const sections = Object.entries(ttData.sections);
  const totalConflicts = sections.reduce((acc, [, s]) => acc + countConflicts(s), 0);

  const cards = [
    {
      href: "/dashboard",
      icon: "📊",
      label: "Dashboard",
      desc: `${sections.length} sections · ${profile.faculties.length} faculty · ${profile.rooms.length} rooms`,
      color: "#818cf8",
      delay: "0.05s",
    },
    {
      href: "/editor",
      icon: "🛠️",
      label: "Timetable Editor",
      desc: "Interactive timetable viewer with conflict detection.",
      color: "#38bdf8",
      delay: "0.1s",
    },
    {
      href: "/setup",
      icon: "⚙️",
      label: "Workload Setup",
      desc: `${profile.subjects.length} subjects · ${profile.calendar.days_per_week} days/week`,
      color: "#4ade80",
      delay: "0.15s",
    },
    {
      href: "/sections",
      icon: "📁",
      label: "Section Profiles",
      desc: `Browse all ${sections.length} section timetables.`,
      color: "#fb923c",
      delay: "0.2s",
    },
    {
      href: "/rooms",
      icon: "🏫",
      label: "Room Directory",
      desc: `${profile.rooms.length} rooms across Vadapalani campus.`,
      color: "#e879f9",
      delay: "0.25s",
    },
    {
      href: "/faculty",
      icon: "👨‍🏫",
      label: "Faculty",
      desc: `${profile.faculties.length} faculty members assigned.`,
      color: "#fbbf24",
      delay: "0.3s",
    },
  ];

  return (
    <main style={{ flex: 1 }}>
      {/* ── Hero ─────────────────────────────────────────────────── */}
      <section
        className="grid-bg animate-fade-in"
        style={{ textAlign: "center", padding: "5rem 1.5rem 4rem", position: "relative", overflow: "hidden" }}
      >
        <div style={{ maxWidth: "760px", margin: "0 auto", position: "relative", zIndex: 1 }}>
          <div
            className="animate-slide-up"
            style={{
              display: "inline-flex", alignItems: "center", gap: "0.5rem",
              padding: "0.35rem 1rem", borderRadius: "99px",
              border: "1px solid rgba(129,140,248,0.35)",
              background: "rgba(129,140,248,0.08)",
              fontSize: "0.8rem", color: "var(--primary)", fontWeight: 600,
              marginBottom: "1.5rem", letterSpacing: "0.04em", textTransform: "uppercase",
            }}
          >
            <span>✦</span> SRM University — SATA Scheduler · {profile.academic_year} {profile.semester_type}
          </div>

          <h1
            className="animate-slide-up"
            style={{
              fontSize: "clamp(2rem, 5vw, 3.25rem)", fontWeight: 800,
              lineHeight: 1.15, letterSpacing: "-0.03em",
              color: "var(--text-heading)", marginBottom: "1.25rem", animationDelay: "0.05s",
            }}
          >
            Intelligent{" "}
            <span
              style={{
                background: "linear-gradient(135deg, var(--primary), var(--accent2))",
                WebkitBackgroundClip: "text", WebkitTextFillColor: "transparent", backgroundClip: "text",
              }}
            >
              Timetable
            </span>{" "}
            Management
          </h1>

          <p
            className="animate-slide-up"
            style={{
              fontSize: "1.1rem", color: "var(--text-muted)", maxWidth: "540px",
              margin: "0 auto 2rem", lineHeight: 1.7, animationDelay: "0.1s",
            }}
          >
            {sections.length} sections scheduled · {profile.faculties.length} faculty ·{" "}
            {profile.rooms.length} rooms ·{" "}
            {totalConflicts === 0 ? (
              <span style={{ color: "var(--success)" }}>✓ No conflicts</span>
            ) : (
              <span style={{ color: "var(--danger)" }}>⚠ {totalConflicts} conflict{totalConflicts > 1 ? "s" : ""}</span>
            )}
          </p>

          <div
            className="animate-slide-up"
            style={{ display: "flex", gap: "1rem", justifyContent: "center", flexWrap: "wrap", animationDelay: "0.15s" }}
          >
            <Link href="/sections" className="btn btn-primary animate-glow">
              Browse Sections →
            </Link>
            <Link href="/dashboard" className="btn btn-ghost">
              View Dashboard
            </Link>
          </div>
        </div>
      </section>

      {/* ── Card Grid ─────────────────────────────────────────────── */}
      <section style={{ width: "100%", maxWidth: "1200px", margin: "0 auto", padding: "2rem 1.5rem 5rem" }}>
        <p style={{ fontSize: "0.75rem", textTransform: "uppercase", letterSpacing: "0.1em", color: "var(--text-muted)", fontWeight: 600, marginBottom: "1.5rem" }}>
          Quick Access
        </p>
        <div className="card-grid">
          {cards.map((c) => (
            <Link
              key={c.href}
              href={c.href}
              className="card animate-slide-up"
              style={{ display: "flex", alignItems: "flex-start", gap: "1rem", padding: "1.5rem", textDecoration: "none", color: "inherit", animationDelay: c.delay }}
            >
              <div
                style={{
                  width: "46px", height: "46px", borderRadius: "var(--radius-md)",
                  background: `${c.color}18`, border: `1px solid ${c.color}40`,
                  display: "flex", alignItems: "center", justifyContent: "center",
                  fontSize: "1.4rem", flexShrink: 0,
                }}
              >
                {c.icon}
              </div>
              <div>
                <h3 style={{ fontWeight: 700, fontSize: "1rem", color: "var(--text-heading)", marginBottom: "0.3rem" }}>
                  {c.label}
                </h3>
                <p style={{ fontSize: "0.85rem", color: "var(--text-muted)", lineHeight: 1.55 }}>
                  {c.desc}
                </p>
              </div>
            </Link>
          ))}
        </div>
      </section>

      {/* ── Footer ───────────────────────────────────────────────── */}
      <footer style={{ textAlign: "center", padding: "1.5rem", fontSize: "0.8rem", color: "var(--text-muted)", borderTop: "1px solid var(--border-color)" }}>
        © SRM University · SATA Scheduler · {profile.academic_year} {profile.semester_type} · Built with Next.js
      </footer>
    </main>
  );
}
