"use client";

import { useEffect, useState, useMemo, Fragment } from "react";
import { DAYS, TimetableData, AcademicProfile, Faculty, Teaching, Subject } from "@/types/timetable";

// ─── Interfaces & Config ─────────────────────────────────────────────────────

interface ToastMessage {
  id: string;
  message: string;
  type: "success" | "error" | "warning" | "info";
}

const API_URL = (process.env.NEXT_PUBLIC_API_URL || "").replace(/\/$/, "");
const HOME_DEPARTMENT = "CSE-ETECH";

export default function SetupPage() {
  // Loaded states
  const [profile, setProfile] = useState<AcademicProfile | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [isResolving, setIsResolving] = useState<boolean>(false);
  const [toasts, setToasts] = useState<ToastMessage[]>([]);

  // Teachings state for interactive assignment edits
  const [teachings, setTeachings] = useState<Teaching[]>([]);
  const [originalTeachings, setOriginalTeachings] = useState<Teaching[]>([]);

  // Editing state for inline teachings editor
  // Holds "cohort_id::course_code" to uniquely identify the row being edited
  const [editingRowKey, setEditingRowKey] = useState<string | null>(null);
  const [activeFacultyEdits, setActiveFacultyEdits] = useState<string[]>([]);
  const [showAllDeptsInDropdown, setShowAllDeptsInDropdown] = useState<boolean>(false);

  // Search & Filter state
  const [searchQuery, setSearchQuery] = useState<string>("");
  const [cohortFilter, setCohortFilter] = useState<string>("all");
  const [deptFilter, setDeptFilter] = useState<string>("all");
  const [facultySearchQuery, setFacultySearchQuery] = useState<string>("");

  // ─── Helper: Show Toast ─────────────────────────────────────────────────────
  function showToast(message: string, type: ToastMessage["type"] = "info") {
    const id = Math.random().toString(36).substring(2, 9);
    setToasts((prev) => [...prev, { id, message, type }]);
    setTimeout(() => {
      setToasts((prev) => prev.filter((t) => t.id !== id));
    }, 4000);
  }

  // ─── Load Academic Profile ──────────────────────────────────────────────────
  async function loadProfile() {
    try {
      setLoading(true);
      const res = await fetch(`${API_URL}/api/profile`);
      if (!res.ok) throw new Error("Failed to fetch academic profile.");
      const data: AcademicProfile = await res.json();
      setProfile(data);
      
      const tList = data.teachings || [];
      setTeachings(JSON.parse(JSON.stringify(tList)));
      setOriginalTeachings(JSON.parse(JSON.stringify(tList)));
    } catch (err) {
      showToast("Error loading academic profile.", "error");
      console.error("Profile fetch error:", err);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadProfile();
  }, []);

  // ─── Helper: Determine recommended department for a teaching row ───────────
  const getRecommendedDepartment = useMemo(() => {
    return (teaching: Teaching, faculties: Faculty[]): string => {
      for (const fid of teaching.assigned_faculty_ids) {
        const found = faculties.find((f) => f.faculty_id === fid);
        if (found) return found.department;
        if (fid.startsWith("TBD_")) {
          const parts = fid.split("_");
          if (parts.length > 1) return parts[1]; // e.g. TBD_MATHS_... -> MATHS
        }
      }
      return HOME_DEPARTMENT;
    };
  }, []);

  // ─── Lists for filters derived from profile ─────────────────────────────────
  const { cohortsList, deptsList, subjectsMap } = useMemo(() => {
    if (!profile) return { cohortsList: [], deptsList: [], subjectsMap: {} };
    
    // Extract unique cohorts from teachings
    const cohorts = Array.from(new Set((profile.teachings || []).map((t) => t.cohort_id))).sort();
    
    // Extract unique departments from faculties
    const depts = Array.from(new Set((profile.faculties || []).map((f) => f.department))).sort();
    
    // Create subjects map for fast lookup
    const subMap: Record<string, Subject> = {};
    (profile.subjects || []).forEach((s) => {
      subMap[s.course_code] = s;
    });

    return { cohortsList: cohorts, deptsList: depts, subjectsMap: subMap };
  }, [profile]);

  // ─── Filtered Teachings ────────────────────────────────────────────────────
  const filteredTeachings = useMemo(() => {
    if (!profile) return [];
    
    return teachings.filter((t) => {
      const sub = subjectsMap[t.course_code];
      const subName = sub ? sub.course_name : "";
      
      // Determine recommended department for this row
      const recDept = getRecommendedDepartment(t, profile.faculties || []);

      // 1. Search Query
      const query = searchQuery.toLowerCase().trim();
      const matchesSearch =
        !query ||
        t.cohort_id.toLowerCase().includes(query) ||
        t.course_code.toLowerCase().includes(query) ||
        subName.toLowerCase().includes(query) ||
        t.assigned_faculty_ids.some((fid) => {
          const f = profile.faculties.find((fac) => fac.faculty_id === fid);
          return (
            fid.toLowerCase().includes(query) ||
            (f && f.name.toLowerCase().includes(query))
          );
        });

      // 2. Cohort Filter
      const matchesCohort = cohortFilter === "all" || t.cohort_id === cohortFilter;

      // 3. Department Filter
      const matchesDept = deptFilter === "all" || recDept === deptFilter;

      return matchesSearch && matchesCohort && matchesDept;
    });
  }, [teachings, searchQuery, cohortFilter, deptFilter, profile, subjectsMap, getRecommendedDepartment]);

  // ─── Assignment Progress Stats ──────────────────────────────────────────────
  const stats = useMemo(() => {
    if (teachings.length === 0) return { total: 0, assigned: 0, percentage: 0 };
    
    let totalAssignments = 0;
    let realAssignments = 0;

    teachings.forEach((t) => {
      t.assigned_faculty_ids.forEach((fid) => {
        totalAssignments++;
        if (!fid.startsWith("TBD_")) {
          realAssignments++;
        }
      });
    });

    const percentage = totalAssignments > 0 ? Math.round((realAssignments / totalAssignments) * 100) : 0;
    return {
      total: totalAssignments,
      assigned: realAssignments,
      percentage
    };
  }, [teachings]);

  // ─── Inline Edit Actions ────────────────────────────────────────────────────
  
  function handleStartEdit(t: Teaching) {
    const key = `${t.cohort_id}::${t.course_code}`;
    setEditingRowKey(key);
    setActiveFacultyEdits([...t.assigned_faculty_ids]);
    setShowAllDeptsInDropdown(false);
  }

  function handleCancelEdit() {
    setEditingRowKey(null);
    setActiveFacultyEdits([]);
  }

  function handleSaveRowEdit(cohortId: string, courseCode: string) {
    if (activeFacultyEdits.length === 0) {
      showToast("At least one faculty member must be assigned.", "warning");
      return;
    }
    
    // Check for duplicate assignments within the same course section
    const unique = new Set(activeFacultyEdits);
    if (unique.size !== activeFacultyEdits.length) {
      showToast("A faculty member cannot be assigned twice to the same subject section.", "warning");
      return;
    }

    setTeachings((prev) =>
      prev.map((t) => {
        if (t.cohort_id === cohortId && t.course_code === courseCode) {
          return {
            ...t,
            assigned_faculty_ids: [...activeFacultyEdits],
          };
        }
        return t;
      })
    );

    setEditingRowKey(null);
    setActiveFacultyEdits([]);
    showToast("Row assignment updated locally! Don't forget to save changes to the server.", "info");
  }

  function handleAddFacultyDropdown() {
    if (!profile) return;
    // Default to the first faculty member in the list or Home Department placeholder
    const defaultFac = profile.faculties[0]?.faculty_id || "TBD_CSE-ETECH_GENERAL";
    setActiveFacultyEdits((prev) => [...prev, defaultFac]);
  }

  function handleRemoveFacultyDropdown(index: number) {
    if (activeFacultyEdits.length <= 1) {
      showToast("A subject must have at least one faculty member assigned.", "warning");
      return;
    }
    setActiveFacultyEdits((prev) => prev.filter((_, i) => i !== index));
  }

  function handleDropdownFacultyChange(index: number, val: string) {
    setActiveFacultyEdits((prev) =>
      prev.map((fid, i) => (i === index ? val : fid))
    );
  }

  // ─── Save All to Server & Re-solve ──────────────────────────────────────────
  
  const hasChanges = useMemo(() => {
    return JSON.stringify(teachings) !== JSON.stringify(originalTeachings);
  }, [teachings, originalTeachings]);

  async function handleSaveAndResolve() {
    if (!hasChanges) {
      showToast("No changes to save.", "info");
      return;
    }

    const confirmSave = window.confirm(
      "Warning: Saving new faculty assignments will automatically trigger a fresh optimization solve.\n\nThis will take approximately 10-60 seconds and will discard any manual drag-and-drop cell adjustments made in the Editor. Are you sure you want to proceed?"
    );

    if (!confirmSave) return;

    try {
      setIsResolving(true);
      const res = await fetch(`${API_URL}/api/profile/teachings`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ teachings }),
      });

      if (!res.ok) {
        const errorData = await res.json();
        throw new Error(errorData.detail || "Solver pipeline failed.");
      }

      showToast("🎉 Faculty assignments saved & solver pipeline finished!", "success");
      
      // Reload profile from scratch to align states
      await loadProfile();
    } catch (err: any) {
      showToast(`Error: ${err.message || "Failed to update assignments"}`, "error");
      console.error("Save & Resolve error:", err);
    } finally {
      setIsResolving(false);
    }
  }

  // ─── Filtering Faculty List (For the base display table) ──────────────────────
  const filteredFaculties = useMemo(() => {
    if (!profile) return [];
    return (profile.faculties || []).filter((f) => {
      const q = facultySearchQuery.toLowerCase().trim();
      return (
        !q ||
        f.name.toLowerCase().includes(q) ||
        f.faculty_id.toLowerCase().includes(q) ||
        f.department.toLowerCase().includes(q)
      );
    });
  }, [profile, facultySearchQuery]);

  // ─── Loading State ──────────────────────────────────────────────────────────

  if (loading) {
    return (
      <main style={{ width: "100%", maxWidth: "1200px", margin: "0 auto", padding: "2.5rem 1.5rem", flex: 1, display: "flex", flexDirection: "column", justifyContent: "center", alignItems: "center", minHeight: "60vh" }}>
        <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: "1rem" }}>
          <div style={{ width: "50px", height: "50px", border: "4px solid var(--border-color)", borderTopColor: "var(--primary)", borderRadius: "50%", animation: "spin 1s linear infinite" }} />
          <p style={{ color: "var(--text-muted)", fontSize: "0.95rem", fontWeight: 500, letterSpacing: "0.02em" }}>
            Loading Academic Setup Profile...
          </p>
        </div>
      </main>
    );
  }

  if (!profile) {
    return (
      <main style={{ width: "100%", maxWidth: "1200px", margin: "0 auto", padding: "2.5rem 1.5rem", flex: 1, display: "flex", flexDirection: "column", justifyContent: "center", alignItems: "center", minHeight: "60vh" }}>
        <p style={{ color: "var(--danger)", fontWeight: 600 }}>Failed to load profile. Please check that the backend solver server is active.</p>
      </main>
    );
  }

  return (
    <main style={{ width: "100%", maxWidth: "1200px", margin: "0 auto", padding: "2.5rem 1.5rem", flex: 1 }}>
      
      {/* ── Toast Notifications ────────────────────────────────────── */}
      <div className="toast" style={{ position: "fixed", bottom: "1.5rem", right: "1.5rem", zIndex: 9999, display: "flex", flexDirection: "column", gap: "0.5rem" }}>
        {toasts.map((t) => {
          const typeColor = t.type === "success" ? "var(--success)" : t.type === "error" ? "var(--danger)" : t.type === "warning" ? "var(--warning)" : "var(--accent2)";
          const icon = t.type === "success" ? "✅" : t.type === "error" ? "❌" : t.type === "warning" ? "⚠️" : "ℹ";
          return (
            <div
              key={t.id}
              className="toast-item"
              style={{
                background: "rgba(22, 27, 34, 0.95)",
                border: `1px solid var(--border-color)`,
                borderLeft: `4px solid ${typeColor}`,
                color: "var(--text-main)",
                padding: "0.75rem 1.25rem",
                borderRadius: "var(--radius-md)",
                fontSize: "0.85rem",
                boxShadow: "var(--shadow-modal)",
                display: "flex",
                alignItems: "center",
                gap: "0.75rem",
                maxWidth: "350px",
              }}
            >
              <span>{icon}</span>
              <div>{t.message}</div>
            </div>
          );
        })}
      </div>

      {/* ── Solver Executing Re-Solve Modal Overlay ───────────────── */}
      {isResolving && (
        <div style={{ position: "fixed", top: 0, left: 0, right: 0, bottom: 0, background: "rgba(13, 17, 23, 0.9)", backdropFilter: "blur(12px)", display: "flex", flexDirection: "column", justifyContent: "center", alignItems: "center", zIndex: 99999, transition: "all 0.3s ease" }} className="animate-fade-in">
          <div style={{ maxWidth: "450px", width: "90%", background: "var(--bg-subtle)", border: "1px solid var(--border-color)", borderRadius: "var(--radius-lg)", padding: "2.5rem", textAlign: "center", boxShadow: "var(--shadow-modal)", display: "flex", flexDirection: "column", alignItems: "center", gap: "1.5rem" }}>
            <div style={{ width: "60px", height: "60px", border: "4px solid var(--border-color)", borderTopColor: "var(--primary)", borderRadius: "50%", animation: "spin 1s linear infinite" }} />
            <div style={{ display: "flex", flexDirection: "column", gap: "0.5rem" }}>
              <h3 style={{ fontSize: "1.25rem", fontWeight: 700, color: "var(--text-heading)" }}>⚡ Re-solving Timetable Workloads</h3>
              <p style={{ fontSize: "0.88rem", color: "var(--text-muted)", lineHeight: 1.5 }}>
                Applying new faculty-subject assignments and running optimization solvers. This usually takes 10 to 60 seconds...
              </p>
            </div>
            <div style={{ width: "100%", background: "var(--bg-muted)", height: "6px", borderRadius: "99px", overflow: "hidden", position: "relative" }}>
              <div style={{ position: "absolute", top: 0, left: 0, height: "100%", width: "40%", background: "linear-gradient(90deg, var(--primary), var(--accent2))", borderRadius: "99px", animation: "shimmer 1.5s infinite linear" }} />
            </div>
            <span style={{ fontSize: "0.75rem", color: "var(--text-faint)", fontWeight: 500 }}>Please do not close this browser window</span>
          </div>
        </div>
      )}

      {/* ── Page Header ───────────────────────────────────────────── */}
      <div className="animate-fade-in" style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-end", marginBottom: "2rem", flexWrap: "wrap", gap: "1rem" }}>
        <div>
          <h2 style={{ fontSize: "1.75rem", fontWeight: 800, color: "var(--text-heading)", marginBottom: "0.4rem", display: "flex", alignItems: "center", gap: "0.5rem" }}>
            <span>🏫</span> Workload Setup & Faculty Assignment
          </h2>
          <p style={{ color: "var(--text-muted)" }}>
            Academic Profile for {profile.academic_year} · {profile.semester_type} Semester
          </p>
        </div>
        {hasChanges && (
          <button
            onClick={handleSaveAndResolve}
            className="btn btn-primary animate-glow"
            style={{ fontWeight: 700, display: "flex", alignItems: "center", gap: "0.5rem" }}
          >
            <span>💾</span> Save Assignments & Re-solve
          </button>
        )}
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "1.5rem", alignItems: "start" }}>

        {/* ── Card 1: Academic Parameters ─────────────────────────── */}
        <div className="card animate-slide-up stagger-1" style={{ padding: "1.75rem" }}>
          <h3 style={{ fontWeight: 700, color: "var(--text-heading)", marginBottom: "1.25rem", display: "flex", alignItems: "center", gap: "0.5rem" }}>
            <span>⚙️</span> Academic Parameters
          </h3>
          {[
            { label: "Academic Year", value: profile.academic_year },
            { label: "Semester Type", value: profile.semester_type },
            { label: "Days per Week", value: `${profile.calendar.days_per_week} days` },
            { label: "Periods per Day", value: `${profile.calendar.periods_per_day} periods` },
            { label: "Lunch Period Index", value: `Period ${profile.calendar.lunch_period_index + 1} (index ${profile.calendar.lunch_period_index})` },
            { label: "Total Rooms", value: profile.rooms.length },
            { label: "Total Subjects", value: profile.subjects.length },
            { label: "Total Faculty Loaded", value: profile.faculties.length },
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

        {/* ── Card 2: Workload Assignment Progress ───────────────── */}
        <div className="card animate-slide-up stagger-2" style={{ padding: "1.75rem", display: "flex", flexDirection: "column", height: "100%", justifyContent: "space-between" }}>
          <div>
            <h3 style={{ fontWeight: 700, color: "var(--text-heading)", marginBottom: "0.5rem", display: "flex", alignItems: "center", gap: "0.5rem" }}>
              <span>📊</span> Workload Assignment Status
            </h3>
            <p style={{ fontSize: "0.8rem", color: "var(--text-muted)", marginBottom: "1.5rem" }}>
              Progress of replacing generic non-home department TBD placeholder faculty slots with real assigned faculty names.
            </p>
          </div>
          
          <div style={{ display: "flex", alignItems: "center", gap: "2rem", background: "var(--bg-muted)", padding: "1.25rem 1.5rem", borderRadius: "var(--radius-lg)", border: "1px solid var(--border-color)", flex: 1, minHeight: "140px" }}>
            {/* Circular Progress Gauge */}
            <div style={{ position: "relative", width: "90px", height: "90px", display: "flex", justifyContent: "center", alignItems: "center" }}>
              <svg width="90" height="90" viewBox="0 0 100 100" style={{ transform: "rotate(-90deg)" }}>
                <circle cx="50" cy="50" r="40" fill="transparent" stroke="var(--border-color)" strokeWidth="8" />
                <circle
                  cx="50"
                  cy="50"
                  r="40"
                  fill="transparent"
                  stroke="var(--primary)"
                  strokeWidth="8"
                  strokeDasharray={`${2 * Math.PI * 40}`}
                  strokeDashoffset={`${2 * Math.PI * 40 * (1 - stats.percentage / 100)}`}
                  strokeLinecap="round"
                  style={{ transition: "stroke-dashoffset 0.8s ease-in-out" }}
                />
              </svg>
              <div style={{ position: "absolute", display: "flex", flexDirection: "column", alignItems: "center" }}>
                <span style={{ fontSize: "1.25rem", fontWeight: 800, color: "var(--text-heading)" }}>{stats.percentage}%</span>
                <span style={{ fontSize: "0.6rem", color: "var(--text-muted)", textTransform: "uppercase", fontWeight: 700 }}>Real Fac.</span>
              </div>
            </div>

            {/* Counts */}
            <div style={{ display: "flex", flexDirection: "column", gap: "0.65rem", flex: 1 }}>
              <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.85rem" }}>
                <span style={{ color: "var(--text-muted)" }}>Total Course Assignments</span>
                <span style={{ fontWeight: 700, color: "var(--text-heading)" }}>{stats.total}</span>
              </div>
              <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.85rem" }}>
                <span style={{ color: "var(--text-muted)" }}>Real Faculty Members</span>
                <span style={{ fontWeight: 700, color: "var(--success)", display: "flex", alignItems: "center", gap: "0.25rem" }}>
                  <span>●</span> {stats.assigned}
                </span>
              </div>
              <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.85rem" }}>
                <span style={{ color: "var(--text-muted)" }}>TBD Placeholders Remaining</span>
                <span style={{ fontWeight: 700, color: "var(--warning)", display: "flex", alignItems: "center", gap: "0.25rem" }}>
                  <span>●</span> {stats.total - stats.assigned}
                </span>
              </div>
            </div>
          </div>
        </div>

        {/* ── Card 3: Interactive Faculty Subject Assignments (NEW) ───── */}
        <div className="card animate-slide-up stagger-3" style={{ padding: "1.75rem", gridColumn: "1 / -1" }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "1.25rem", flexWrap: "wrap", gap: "1rem" }}>
            <div>
              <h3 style={{ fontWeight: 700, color: "var(--text-heading)", marginBottom: "0.25rem", display: "flex", alignItems: "center", gap: "0.5rem" }}>
                <span>✍️</span> Faculty-Subject Assignments ({filteredTeachings.length})
              </h3>
              <p style={{ fontSize: "0.8rem", color: "var(--text-muted)" }}>
                Click [Edit] on any row to map a real, qualified academic faculty member to a course cohort.
              </p>
            </div>
            
            {/* Search and Filters */}
            <div style={{ display: "flex", alignItems: "center", gap: "0.75rem", flexWrap: "wrap", fontSize: "0.8rem" }}>
              <input
                type="text"
                placeholder="Search cohort, subject, faculty..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                style={{ padding: "0.45rem 0.85rem", background: "var(--bg-muted)", border: "1px solid var(--border-color)", borderRadius: "var(--radius-md)", color: "var(--text-heading)", minWidth: "220px" }}
              />
              
              <select
                value={cohortFilter}
                onChange={(e) => setCohortFilter(e.target.value)}
                style={{ padding: "0.45rem 0.85rem", background: "var(--bg-muted)", border: "1px solid var(--border-color)", borderRadius: "var(--radius-md)", color: "var(--text-heading)", cursor: "pointer" }}
              >
                <option value="all">All Cohorts</option>
                {cohortsList.map((c) => (
                  <option key={c} value={c}>{c}</option>
                ))}
              </select>

              <select
                value={deptFilter}
                onChange={(e) => setDeptFilter(e.target.value)}
                style={{ padding: "0.45rem 0.85rem", background: "var(--bg-muted)", border: "1px solid var(--border-color)", borderRadius: "var(--radius-md)", color: "var(--text-heading)", cursor: "pointer" }}
              >
                <option value="all">All Departments</option>
                {deptsList.map((d) => (
                  <option key={d} value={d}>{d}</option>
                ))}
              </select>
            </div>
          </div>

          {/* Teachings Table Wrapper */}
          <div style={{ overflowY: "auto", maxHeight: "650px", border: "1px solid var(--border-color)", borderRadius: "var(--radius-md)", background: "rgba(22, 27, 34, 0.4)" }}>
            <table style={{ width: "100%", borderCollapse: "collapse", fontSize: "0.83rem", textAlign: "left" }}>
              <thead style={{ position: "sticky", top: 0, background: "var(--bg-subtle)", zIndex: 10, borderBottom: "2px solid var(--border-color)" }}>
                <tr>
                  {["Cohort / Target", "Subject", "Assigned Faculty Member", "Actions"].map((h) => (
                    <th key={h} style={{ padding: "0.75rem 1rem", fontSize: "0.72rem", textTransform: "uppercase", letterSpacing: "0.06em", color: "var(--text-muted)", fontWeight: 700 }}>
                      {h}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {filteredTeachings.length === 0 ? (
                  <tr>
                    <td colSpan={4} style={{ padding: "3rem", textAlign: "center", color: "var(--text-muted)" }}>
                      No matching workload teachings found. Check your search query and filters.
                    </td>
                  </tr>
                ) : (
                  filteredTeachings.map((t, idx) => {
                    const rowKey = `${t.cohort_id}::${t.course_code}`;
                    const isEditing = editingRowKey === rowKey;
                    const sub = subjectsMap[t.course_code];
                    const recDept = getRecommendedDepartment(t, profile.faculties || []);

                    return (
                      <tr
                        key={rowKey}
                        style={{
                          borderBottom: "1px solid var(--border-color)",
                          background: isEditing ? "rgba(129, 140, 248, 0.04)" : idx % 2 === 0 ? "transparent" : "rgba(255, 255, 255, 0.01)",
                          transition: "background 0.2s ease"
                        }}
                      >
                        {/* 1. Cohort info */}
                        <td style={{ padding: "0.85rem 1rem", verticalAlign: "middle" }}>
                          <span style={{ fontWeight: 600, color: "var(--text-heading)", display: "block" }}>{t.cohort_id}</span>
                          <span style={{ fontSize: "0.7rem", color: "var(--text-faint)", fontWeight: 500 }}>Rec. Dept: {recDept}</span>
                        </td>

                        {/* 2. Subject Info */}
                        <td style={{ padding: "0.85rem 1rem", verticalAlign: "middle", maxWidth: "320px" }}>
                          <div style={{ fontSize: "0.82rem", fontWeight: 600, color: "var(--text-heading)", textOverflow: "ellipsis", overflow: "hidden", whiteSpace: "nowrap" }}>
                            {sub ? sub.course_name : "Unknown Subject"}
                          </div>
                          <div style={{ display: "flex", alignItems: "center", gap: "0.5rem", marginTop: "0.2rem" }}>
                            <span style={{ fontSize: "0.7rem", color: "var(--text-muted)", fontWeight: 500 }}>{t.course_code}</span>
                            {sub && (
                              <span style={{
                                fontSize: "0.6rem",
                                fontWeight: 700,
                                color: sub.type === "LAB" ? "#38bdf8" : sub.type === "JOINT" ? "#818cf8" : "#4ade80",
                                background: sub.type === "LAB" ? "#38bdf815" : sub.type === "JOINT" ? "#818cf815" : "#4ade8015",
                                padding: "0.08rem 0.35rem",
                                borderRadius: "99px"
                              }}>
                                {sub.type}
                              </span>
                            )}
                          </div>
                        </td>

                        {/* 3. Assigned Faculty Badges / Inputs */}
                        <td style={{ padding: "0.85rem 1rem", verticalAlign: "middle" }}>
                          {isEditing ? (
                            // Row Editing Form
                            <div style={{ display: "flex", flexDirection: "column", gap: "0.5rem", maxWidth: "420px" }}>
                              {activeFacultyEdits.map((fid, editIdx) => {
                                // Filter faculties shown in dropdown options
                                const options = (profile.faculties || []).filter((fac) => {
                                  if (showAllDeptsInDropdown) return true;
                                  // Keep target department + Home department as fallbacks
                                  return fac.department === recDept || fac.department === HOME_DEPARTMENT;
                                });

                                // Sort options: real faculties first (human names), then placeholders
                                const sortedOptions = [...options].sort((a, b) => {
                                  const aTBD = a.faculty_id.startsWith("TBD_");
                                  const bTBD = b.faculty_id.startsWith("TBD_");
                                  if (aTBD !== bTBD) return aTBD ? 1 : -1;
                                  return a.name.localeCompare(b.name);
                                });

                                return (
                                  <div key={editIdx} style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
                                    <select
                                      value={fid}
                                      onChange={(e) => handleDropdownFacultyChange(editIdx, e.target.value)}
                                      style={{ flex: 1, padding: "0.4rem 0.6rem", background: "var(--bg-color)", border: "1px solid var(--border-strong)", borderRadius: "var(--radius-sm)", color: "var(--text-heading)", fontSize: "0.8rem", cursor: "pointer" }}
                                    >
                                      {sortedOptions.map((fac) => (
                                        <option key={fac.faculty_id} value={fac.faculty_id}>
                                          {fac.name} ({fac.department})
                                        </option>
                                      ))}
                                    </select>
                                    <button
                                      type="button"
                                      onClick={() => handleRemoveFacultyDropdown(editIdx)}
                                      title="Remove this instructor slot"
                                      style={{ padding: "0.4rem 0.6rem", background: "rgba(248, 81, 73, 0.1)", border: "1px solid rgba(248, 81, 73, 0.2)", borderRadius: "var(--radius-sm)", color: "var(--danger)", cursor: "pointer", transition: "all 0.2s" }}
                                    >
                                      ✕
                                    </button>
                                  </div>
                                );
                              })}
                              
                              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginTop: "0.25rem" }}>
                                <button
                                  type="button"
                                  onClick={handleAddFacultyDropdown}
                                  style={{ background: "transparent", border: "none", color: "var(--primary)", fontSize: "0.75rem", fontWeight: 600, cursor: "pointer", display: "flex", alignItems: "center", gap: "0.25rem" }}
                                >
                                  ➕ Add Instructor Slot
                                </button>
                                <label style={{ display: "flex", alignItems: "center", gap: "0.35rem", fontSize: "0.75rem", color: "var(--text-muted)", cursor: "pointer" }}>
                                  <input
                                    type="checkbox"
                                    checked={showAllDeptsInDropdown}
                                    onChange={(e) => setShowAllDeptsInDropdown(e.target.checked)}
                                    style={{ accentColor: "var(--primary)" }}
                                  />
                                  Show all departments
                                </label>
                              </div>
                            </div>
                          ) : (
                            // Row Static Display
                            <div style={{ display: "flex", flexWrap: "wrap", gap: "0.4rem" }}>
                              {t.assigned_faculty_ids.map((fid, fIdx) => {
                                const isTBD = fid.startsWith("TBD_");
                                const resolvedName = profile.faculties.find((f) => f.faculty_id === fid)?.name || fid;
                                return (
                                  <span
                                    key={`${fid}-${fIdx}`}
                                    className="badge"
                                    style={{
                                      background: isTBD ? "rgba(210, 153, 34, 0.12)" : "rgba(63, 185, 80, 0.12)",
                                      border: isTBD ? "1px solid rgba(210, 153, 34, 0.3)" : "1px solid rgba(63, 185, 80, 0.3)",
                                      color: isTBD ? "var(--warning)" : "var(--success)",
                                      padding: "0.25rem 0.6rem",
                                      display: "inline-flex",
                                      alignItems: "center",
                                      gap: "0.3rem"
                                    }}
                                    title={fid}
                                  >
                                    <span>{isTBD ? "⚠️" : "👨‍🏫"}</span>
                                    <span>{resolvedName}</span>
                                  </span>
                                );
                              })}
                            </div>
                          )}
                        </td>

                        {/* 4. Actions */}
                        <td style={{ padding: "0.85rem 1rem", verticalAlign: "middle" }}>
                          {isEditing ? (
                            <div style={{ display: "flex", gap: "0.4rem" }}>
                              <button
                                onClick={() => handleSaveRowEdit(t.cohort_id, t.course_code)}
                                className="btn btn-primary"
                                style={{ padding: "0.3rem 0.65rem", fontSize: "0.75rem" }}
                              >
                                ✔ Done
                              </button>
                              <button
                                onClick={handleCancelEdit}
                                className="btn btn-ghost"
                                style={{ padding: "0.3rem 0.65rem", fontSize: "0.75rem" }}
                              >
                                Cancel
                              </button>
                            </div>
                          ) : (
                            <button
                              onClick={() => handleStartEdit(t)}
                              className="btn btn-ghost"
                              style={{ padding: "0.3rem 0.65rem", fontSize: "0.75rem" }}
                              disabled={editingRowKey !== null}
                            >
                              ✏️ Edit
                            </button>
                          )}
                        </td>
                      </tr>
                    );
                  })
                )}
              </tbody>
            </table>
          </div>
        </div>

        {/* ── Card 4: Subject Curriculum Reference list ─────────────── */}
        <div className="card animate-slide-up stagger-4" style={{ padding: "1.75rem", overflowY: "auto", maxHeight: "520px" }}>
          <h3 style={{ fontWeight: 700, color: "var(--text-heading)", marginBottom: "1.25rem", display: "flex", alignItems: "center", gap: "0.5rem" }}>
            <span>📚</span> Subjects Reference ({profile.subjects.length})
          </h3>
          <div style={{ display: "flex", flexDirection: "column", gap: "0.5rem" }}>
            {profile.subjects.map((s) => {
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

        {/* ── Card 5: Loaded Faculty Directory Reference Table ────────── */}
        <div className="card animate-slide-up stagger-5" style={{ padding: "1.75rem", overflowY: "auto", maxHeight: "520px" }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "1.25rem" }}>
            <h3 style={{ fontWeight: 700, color: "var(--text-heading)", display: "flex", alignItems: "center", gap: "0.5rem" }}>
              <span>👨‍🏫</span> Faculty Roster ({profile.faculties.length})
            </h3>
            <input
              type="text"
              placeholder="Search faculty..."
              value={facultySearchQuery}
              onChange={(e) => setFacultySearchQuery(e.target.value)}
              style={{ padding: "0.35rem 0.65rem", background: "var(--bg-muted)", border: "1px solid var(--border-color)", borderRadius: "var(--radius-md)", color: "var(--text-heading)", fontSize: "0.75rem", minWidth: "150px" }}
            />
          </div>
          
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
              {filteredFaculties.map((f, i) => (
                <tr key={`${f.faculty_id}-${i}`} style={{ borderBottom: "1px solid var(--border-color)" }}>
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
