import type { Metadata } from "next";
import { loadAcademicProfile, loadTimetableData } from "@/utils/dataLoader";

export const metadata: Metadata = { title: "Faculty" };

export default async function FacultyPage() {
  const [profile, ttData] = await Promise.all([
    loadAcademicProfile(),
    loadTimetableData(),
  ]);

  // Build a map: faculty_id → set of course codes they teach
  const facultyCourses: Record<string, Set<string>> = {};
  const facultySections: Record<string, Set<string>> = {};

  for (const [secKey, sec] of Object.entries(ttData.sections)) {
    for (const events of Object.values(sec.dto.grid_data)) {
      for (const evt of events) {
        for (const instructor of evt.instructors) {
          if (!facultyCourses[instructor]) facultyCourses[instructor] = new Set();
          if (!facultySections[instructor]) facultySections[instructor] = new Set();
          facultyCourses[instructor].add(evt.course_code);
          facultySections[instructor].add(secKey);
        }
      }
    }
  }

  const faculty = profile.faculties;

  // Compute approximate load: periods / week = sum of slots assigned
  // We'll use number of unique (course, section) combos × weekly_hours approximation
  const subjectMap: Record<string, number> = {};
  for (const s of profile.subjects) subjectMap[s.course_code] = s.weekly_hours;

  return (
    <main style={{ width: "100%", maxWidth: "1200px", margin: "0 auto", padding: "2.5rem 1.5rem", flex: 1 }}>
      <div className="animate-fade-in" style={{ marginBottom: "2rem" }}>
        <h2 style={{ fontSize: "1.75rem", fontWeight: 800, color: "var(--text-heading)", marginBottom: "0.4rem" }}>
          Faculty
        </h2>
        <p style={{ color: "var(--text-muted)" }}>
          {faculty.length} faculty members from the academic profile. Course assignments derived from generated timetable.
        </p>
      </div>

      <div style={{ display: "flex", flexDirection: "column", gap: "0.75rem" }}>
        {faculty.map((f, i) => {
          const courses = [...(facultyCourses[f.faculty_id] ?? [])];
          const sections = [...(facultySections[f.faculty_id] ?? [])];
          const isTBD = f.faculty_id.startsWith("TBD_") || f.faculty_id.startsWith("NF-");

          return (
            <div
              key={f.faculty_id}
              className={`card animate-slide-up stagger-${Math.min((i % 5) + 1, 5)}`}
              style={{ padding: "1.1rem 1.4rem", display: "flex", alignItems: "center", gap: "1.25rem", flexWrap: "wrap" }}
            >
              {/* Avatar */}
              <div
                style={{
                  width: 44, height: 44, borderRadius: "50%",
                  background: isTBD
                    ? "rgba(139,148,158,0.2)"
                    : "linear-gradient(135deg, var(--primary), var(--accent2))",
                  display: "flex", alignItems: "center", justifyContent: "center",
                  fontWeight: 700, fontSize: "0.95rem", color: "#fff", flexShrink: 0,
                  border: isTBD ? "1px solid var(--border-color)" : "none",
                }}
              >
                {isTBD
                  ? "?"
                  : f.name.split(" ").filter(Boolean).slice(-2).map((n) => n[0]).join("")}
              </div>

              {/* Info */}
              <div style={{ flex: 1, minWidth: "160px" }}>
                <div
                  style={{
                    fontWeight: 600,
                    color: isTBD ? "var(--text-muted)" : "var(--text-heading)",
                    marginBottom: "0.15rem",
                    fontSize: "0.9rem",
                  }}
                >
                  {f.name}
                </div>
                <div style={{ fontSize: "0.75rem", color: "var(--text-muted)" }}>
                  {f.department}
                </div>
              </div>

              {/* Courses */}
              <div style={{ display: "flex", gap: "0.35rem", flexWrap: "wrap", flex: 2, minWidth: "120px" }}>
                {courses.length > 0 ? (
                  courses.slice(0, 6).map((c) => (
                    <span key={c} className="badge badge-primary" style={{ fontSize: "0.68rem" }}>{c}</span>
                  ))
                ) : (
                  <span style={{ fontSize: "0.75rem", color: "var(--text-muted)" }}>No assignments</span>
                )}
                {courses.length > 6 && (
                  <span className="badge" style={{ fontSize: "0.68rem", background: "var(--bg-muted)", color: "var(--text-muted)" }}>
                    +{courses.length - 6}
                  </span>
                )}
              </div>

              {/* Sections count */}
              <div style={{ textAlign: "center", minWidth: "56px" }}>
                <div style={{ fontSize: "1.1rem", fontWeight: 700, color: "var(--accent2)" }}>
                  {sections.length}
                </div>
                <div style={{ fontSize: "0.68rem", color: "var(--text-muted)" }}>Sections</div>
              </div>
            </div>
          );
        })}
      </div>
    </main>
  );
}
