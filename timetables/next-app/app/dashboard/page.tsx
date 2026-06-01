"use client";

import { useEffect, useState, useMemo } from "react";
import Link from "next/link";
import { countConflicts, TimetableData, AcademicProfile } from "@/types/timetable";

// ─── Interfaces & Config ─────────────────────────────────────────────────────

const API_URL = (process.env.NEXT_PUBLIC_API_URL || "").replace(/\/$/, "");

type SortField = "section" | "room" | "periods" | "conflicts";
type SortOrder = "asc" | "desc";

export default function DashboardPage() {
  const [ttData, setTtData] = useState<TimetableData | null>(null);
  const [profile, setProfile] = useState<AcademicProfile | null>(null);
  const [loading, setLoading] = useState<boolean>(true);

  // Sorting & Filtering State
  const [sortBy, setSortBy] = useState<SortField>("section");
  const [sortOrder, setSortOrder] = useState<SortOrder>("asc");
  const [selectedYear, setSelectedYear] = useState<string>("all");
  const [searchQuery, setSearchQuery] = useState<string>("");
  const [showAll, setShowAll] = useState<boolean>(false);

  // ─── Initial Data Fetch ─────────────────────────────────────────────────────
  useEffect(() => {
    async function loadDashboardData() {
      try {
        setLoading(true);
        const [ttRes, profRes] = await Promise.all([
          fetch(`${API_URL}/api/schedule`),
          fetch(`${API_URL}/api/profile`),
        ]);

        if (!ttRes.ok || !profRes.ok) throw new Error("Failed to load dashboard parameters.");

        const tt = await ttRes.json();
        const prof = await profRes.json();

        setTtData(tt);
        setProfile(prof);
      } catch (err) {
        console.error("Dashboard load error:", err);
      } finally {
        setLoading(false);
      }
    }

    loadDashboardData();
  }, []);

  // ─── Helper: Parse Year Category from Key ──────────────────────────────────
  const getYearCategory = (key: string): string => {
    const k = key.toUpperCase();
    if (k.includes("M.TECH") || k.includes("MTECH")) return "MTech";
    if (k.startsWith("Y1") || k.includes("YEAR-1") || k.includes("YEAR1")) return "Y1";
    if (k.startsWith("Y2") || k.includes("YEAR-2") || k.includes("YEAR2")) return "Y2";
    if (k.startsWith("Y3") || k.includes("YEAR-3") || k.includes("YEAR3")) return "Y3";
    if (k.startsWith("Y4") || k.includes("YEAR-4") || k.includes("YEAR4")) return "Y4";
    return "other";
  };

  // ─── Computed Metrics ───────────────────────────────────────────────────────
  const metrics = useMemo(() => {
    if (!ttData || !profile) return { totalSections: 0, totalRooms: 0, totalFaculty: 0, totalConflicts: 0, totalPeriods: 0 };

    const sections = Object.entries(ttData.sections);
    const totalSections = sections.length;
    const totalRooms = profile.rooms.length;
    const totalFaculty = profile.faculties.length;
    const totalConflicts = sections.reduce((acc, [, sec]) => acc + countConflicts(sec), 0);
    const totalPeriods = sections.reduce((acc, [, sec]) => acc + sec.dto.total_active_periods, 0);

    return { totalSections, totalRooms, totalFaculty, totalConflicts, totalPeriods };
  }, [ttData, profile]);

  const stats = useMemo(() => {
    const m = metrics;
    return [
      { label: "Sections", value: m.totalSections, icon: "📁", color: "#818cf8" },
      { label: "Faculty", value: m.totalFaculty, icon: "👨‍🏫", color: "#38bdf8" },
      { label: "Rooms", value: m.totalRooms, icon: "🏫", color: "#4ade80" },
      { label: "Total Periods", value: m.totalPeriods, icon: "🕐", color: "#fb923c" },
      { label: "Conflicts", value: m.totalConflicts, icon: "⚠️", color: m.totalConflicts > 0 ? "#f85149" : "#4ade80" },
    ];
  }, [metrics]);

  const roomMap = useMemo(() => {
    if (!profile) return new Map();
    return new Map(profile.rooms.map((r) => [r.room_id, r]));
  }, [profile]);

  // ─── Filtered and Sorted Sections List ──────────────────────────────────────
  const processedSections = useMemo(() => {
    if (!ttData) return [];

    const rawSections = Object.entries(ttData.sections);

    // 1. Apply Search and Year Filters
    const filtered = rawSections.filter(([key, sec]) => {
      const q = searchQuery.toLowerCase().trim();
      const matchesSearch =
        !q ||
        key.toLowerCase().includes(q) ||
        sec.label.toLowerCase().includes(q) ||
        sec.home_room.toLowerCase().includes(q);

      const matchesYear =
        selectedYear === "all" || getYearCategory(key) === selectedYear;

      return matchesSearch && matchesYear;
    });

    // 2. Apply Sorting
    return filtered.sort((a, b) => {
      let valA: any = a[0];
      let valB: any = b[0];

      if (sortBy === "room") {
        valA = a[1].home_room;
        valB = b[1].home_room;
      } else if (sortBy === "periods") {
        valA = a[1].dto.total_active_periods;
        valB = b[1].dto.total_active_periods;
      } else if (sortBy === "conflicts") {
        valA = countConflicts(a[1]);
        valB = countConflicts(b[1]);
      }

      if (valA < valB) return sortOrder === "asc" ? -1 : 1;
      if (valA > valB) return sortOrder === "asc" ? 1 : -1;
      return 0;
    });
  }, [ttData, searchQuery, selectedYear, sortBy, sortOrder]);

  // ─── Section display slicing (8 rows or all rows) ───────────────────────────
  const visibleSections = useMemo(() => {
    if (showAll) return processedSections;
    return processedSections.slice(0, 8);
  }, [processedSections, showAll]);

  // ─── Header Sort Toggle click handler ──────────────────────────────────────
  const toggleSort = (field: SortField) => {
    if (sortBy === field) {
      setSortOrder((prev) => (prev === "asc" ? "desc" : "asc"));
    } else {
      setSortBy(field);
      setSortOrder("asc");
    }
  };

  // ─── Loading Shimmer ────────────────────────────────────────────────────────
  if (loading || !profile || !ttData) {
    return (
      <main style={{ width: "100%", maxWidth: "1200px", margin: "0 auto", padding: "2.5rem 1.5rem", flex: 1, display: "flex", flexDirection: "column", justifyContent: "center", alignItems: "center", minHeight: "60vh" }}>
        <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: "1rem" }}>
          <div style={{ width: "50px", height: "50px", border: "4px solid var(--border-color)", borderTopColor: "var(--primary)", borderRadius: "50%", animation: "spin 1s linear infinite" }} />
          <p style={{ color: "var(--text-muted)", fontSize: "0.95rem", fontWeight: 500, letterSpacing: "0.02em" }}>
            Assembling Dashboard Hub...
          </p>
        </div>
      </main>
    );
  }

  return (
    <main style={{ width: "100%", maxWidth: "1200px", margin: "0 auto", padding: "2.5rem 1.5rem", flex: 1 }}>
      
      {/* ── Page Header ───────────────────────────────────────────── */}
      <div className="animate-fade-in" style={{ marginBottom: "2rem" }}>
        <h2 style={{ fontSize: "1.75rem", fontWeight: 800, color: "var(--text-heading)", marginBottom: "0.3rem", display: "flex", alignItems: "center", gap: "0.5rem" }}>
          <span>📊</span> Timetable Dashboard
        </h2>
        <p style={{ color: "var(--text-muted)" }}>
          {profile.academic_year} · {profile.semester_type} Semester ·{" "}
          {profile.calendar.days_per_week} days/week · {profile.calendar.periods_per_day} periods/day
        </p>
      </div>

      {/* ── Cards Grid ────────────────────────────────────────────── */}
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

      {/* ── Table Card ────────────────────────────────────────────── */}
      <div className="card animate-slide-up" style={{ padding: "1.75rem" }}>
        
        {/* Card Header & Controls */}
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "1.5rem", flexWrap: "wrap", gap: "1rem" }}>
          <div>
            <h3 style={{ fontWeight: 700, color: "var(--text-heading)", marginBottom: "0.25rem" }}>
              Section Overview
            </h3>
            <p style={{ fontSize: "0.8rem", color: "var(--text-muted)" }}>
              Interactive list of curriculum workloads. Click headers to sort by year, class, and conflicts.
            </p>
          </div>

          <div style={{ display: "flex", alignItems: "center", gap: "0.75rem", flexWrap: "wrap", fontSize: "0.8rem" }}>
            {/* Search Input */}
            <input
              type="text"
              placeholder="Search section or room..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              style={{
                padding: "0.4rem 0.85rem",
                background: "var(--bg-muted)",
                border: "1px solid var(--border-color)",
                borderRadius: "var(--radius-md)",
                color: "var(--text-heading)",
                minWidth: "180px",
                outline: "none"
              }}
            />

            {/* Year Filters (Tabs Style) */}
            <div style={{ display: "flex", background: "var(--bg-muted)", padding: "0.2rem", borderRadius: "var(--radius-md)", border: "1px solid var(--border-color)" }}>
              {[
                { id: "all", label: "All" },
                { id: "Y1", label: "Y1" },
                { id: "Y2", label: "Y2" },
                { id: "Y3", label: "Y3" },
                { id: "Y4", label: "Y4" },
                { id: "MTech", label: "M.Tech" }
              ].map((tab) => (
                <button
                  key={tab.id}
                  onClick={() => setSelectedYear(tab.id)}
                  style={{
                    padding: "0.25rem 0.6rem",
                    border: "none",
                    background: selectedYear === tab.id ? "var(--primary)" : "transparent",
                    color: selectedYear === tab.id ? "#ffffff" : "var(--text-muted)",
                    borderRadius: "4px",
                    cursor: "pointer",
                    fontWeight: 600,
                    fontSize: "0.75rem",
                    transition: "all 0.2s ease"
                  }}
                >
                  {tab.label}
                </button>
              ))}
            </div>

            {/* Toggle show all */}
            <label style={{ display: "flex", alignItems: "center", gap: "0.35rem", cursor: "pointer", color: "var(--text-muted)", fontWeight: 500 }}>
              <input
                type="checkbox"
                checked={showAll}
                onChange={(e) => setShowAll(e.target.checked)}
                style={{ accentColor: "var(--primary)" }}
              />
              Show All ({processedSections.length})
            </label>
          </div>
        </div>

        {/* Section Table */}
        <table style={{ width: "100%", borderCollapse: "collapse", fontSize: "0.85rem", textAlign: "left" }}>
          <thead>
            <tr style={{ borderBottom: "2px solid var(--border-color)", background: "rgba(22, 27, 34, 0.4)" }}>
              {/* SECTION ID (Sortable) */}
              <th 
                onClick={() => toggleSort("section")}
                style={{ padding: "0.75rem 1rem", color: "var(--text-muted)", fontWeight: 700, fontSize: "0.73rem", textTransform: "uppercase", letterSpacing: "0.06em", cursor: "pointer", userSelect: "none" }}
              >
                Section {sortBy === "section" ? (sortOrder === "asc" ? "▲" : "▼") : ""}
              </th>

              {/* LABEL (Static) */}
              <th style={{ padding: "0.75rem 1rem", color: "var(--text-muted)", fontWeight: 700, fontSize: "0.73rem", textTransform: "uppercase", letterSpacing: "0.06em" }}>
                Label
              </th>

              {/* HOME ROOM (Sortable) */}
              <th 
                onClick={() => toggleSort("room")}
                style={{ padding: "0.75rem 1rem", color: "var(--text-muted)", fontWeight: 700, fontSize: "0.73rem", textTransform: "uppercase", letterSpacing: "0.06em", cursor: "pointer", userSelect: "none" }}
              >
                Home Room {sortBy === "room" ? (sortOrder === "asc" ? "▲" : "▼") : ""}
              </th>

              {/* PERIODS (Sortable) */}
              <th 
                onClick={() => toggleSort("periods")}
                style={{ padding: "0.75rem 1rem", color: "var(--text-muted)", fontWeight: 700, fontSize: "0.73rem", textTransform: "uppercase", letterSpacing: "0.06em", cursor: "pointer", userSelect: "none" }}
              >
                Periods {sortBy === "periods" ? (sortOrder === "asc" ? "▲" : "▼") : ""}
              </th>

              {/* STATUS (Static) */}
              <th style={{ padding: "0.75rem 1rem", color: "var(--text-muted)", fontWeight: 700, fontSize: "0.73rem", textTransform: "uppercase", letterSpacing: "0.06em" }}>
                Status
              </th>

              {/* CONFLICTS (Sortable) */}
              <th 
                onClick={() => toggleSort("conflicts")}
                style={{ padding: "0.75rem 1rem", color: "var(--text-muted)", fontWeight: 700, fontSize: "0.73rem", textTransform: "uppercase", letterSpacing: "0.06em", cursor: "pointer", userSelect: "none" }}
              >
                Conflicts {sortBy === "conflicts" ? (sortOrder === "asc" ? "▲" : "▼") : ""}
              </th>
            </tr>
          </thead>
          <tbody>
            {visibleSections.length === 0 ? (
              <tr>
                <td colSpan={6} style={{ padding: "3rem", textAlign: "center", color: "var(--text-muted)" }}>
                  No matching section classes found. Customize your filter query above.
                </td>
              </tr>
            ) : (
              visibleSections.map(([key, sec], idx) => {
                const conflicts = countConflicts(sec);
                const isStable = sec.dto.view_status === "PROJECTIONS_STABLE";
                const statusColor = isStable ? "var(--success)" : "var(--warning)";
                
                return (
                  <tr 
                    key={key} 
                    style={{ 
                      borderBottom: "1px solid var(--border-color)",
                      background: idx % 2 === 0 ? "transparent" : "rgba(255, 255, 255, 0.01)",
                      transition: "background 0.2s ease"
                    }}
                    className="hover-row"
                  >
                    {/* SECTION ID link */}
                    <td style={{ padding: "0.75rem 1rem" }}>
                      <Link
                        href={`/sections/${sec.safe_id}`}
                        style={{ color: "var(--primary)", fontWeight: 700, textDecoration: "none", fontSize: "0.82rem" }}
                      >
                        {key}
                      </Link>
                    </td>

                    {/* LABEL info */}
                    <td style={{ padding: "0.75rem 1rem", color: "var(--text-main)", maxWidth: "250px" }}>
                      <span style={{ fontSize: "0.8rem", fontWeight: 500 }}>{sec.label}</span>
                    </td>

                    {/* HOME ROOM badge */}
                    <td style={{ padding: "0.75rem 1rem" }}>
                      <span className="badge badge-primary" style={{ fontSize: "0.72rem", display: "inline-flex", alignItems: "center", gap: "0.3rem" }}>
                        <span>{roomMap.get(sec.home_room)?.type === "LABORATORY" ? "💻" : "🏛️"}</span>
                        <span>{sec.home_room}</span>
                      </span>
                    </td>

                    {/* PERIODS total hours */}
                    <td style={{ padding: "0.75rem 1rem", color: "var(--text-heading)", fontWeight: 600 }}>
                      {sec.dto.total_active_periods}
                    </td>

                    {/* STATUS label */}
                    <td style={{ padding: "0.75rem 1rem" }}>
                      <span
                        className="badge"
                        style={{
                          background: `${statusColor}18`,
                          color: statusColor,
                          border: `1px solid ${statusColor}40`,
                          fontSize: "0.7rem",
                        }}
                      >
                        {isStable ? "✓ Stable" : sec.dto.view_status}
                      </span>
                    </td>

                    {/* CONFLICTS indicator */}
                    <td style={{ padding: "0.75rem 1rem" }}>
                      {conflicts > 0 ? (
                        <span className="badge badge-danger">{conflicts}</span>
                      ) : (
                        <span className="badge badge-success">None</span>
                      )}
                    </td>
                  </tr>
                );
              })
            )}
          </tbody>
        </table>
        
        {/* Table Footer Stats */}
        {processedSections.length > 8 && !showAll && (
          <p style={{ marginTop: "1rem", fontSize: "0.78rem", color: "var(--text-muted)", textAlign: "center" }}>
            Showing 8 of {processedSections.length} filtered sections ·{" "}
            <button 
              onClick={() => setShowAll(true)}
              style={{ background: "transparent", border: "none", color: "var(--primary)", cursor: "pointer", fontWeight: 600, padding: 0, textDecoration: "underline" }}
            >
              Show all
            </button>
          </p>
        )}
      </div>
    </main>
  );
}
