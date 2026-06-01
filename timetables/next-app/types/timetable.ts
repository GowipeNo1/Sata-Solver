// ─── Core types derived from timetable_data.json ────────────────────────────

export interface TimetableEvent {
  event_id: string;
  course_code: string;
  course_name: string;
  room_assigned: string;
  instructors: string[];
  cohorts: string[];
  is_elective: boolean;
  conflict: boolean;
  conflict_details: string | null;
}

/** grid_data: slot_index (string) → TimetableEvent[] */
export type GridData = Record<string, TimetableEvent[]>;

export interface SectionDTO {
  view_status: string;
  total_active_periods: number;
  grid_data: GridData;
}

export interface SectionEntry {
  safe_id: string;
  label: string;
  home_room: string;
  dto: SectionDTO;
  files: { html: string; csv: string; pdf: string };
}

export interface TimetableData {
  sections: Record<string, SectionEntry>;
}

// ─── Academic profile types ──────────────────────────────────────────────────

export interface Room {
  room_id: string;
  name: string;
  type: "LECTURE_HALL" | "LABORATORY" | string;
  capacity: number;
  building: string;
}

export interface Subject {
  course_code: string;
  course_name: string;
  type: "THEORY" | "LAB" | "JOINT" | string;
  weekly_hours: number;
}

export interface Faculty {
  faculty_id: string;
  name: string;
  department: string;
}

export interface AcademicCalendar {
  days_per_week: number;
  periods_per_day: number;
  lunch_period_index: number;
}

export interface Teaching {
  cohort_id: string;
  course_code: string;
  assigned_faculty_ids: string[];
}

export interface AcademicProfile {
  academic_year: string;
  semester_type: string;
  calendar: AcademicCalendar;
  rooms: Room[];
  subjects: Subject[];
  faculties: Faculty[];
  teachings: Teaching[];
}

// ─── Grid helpers ────────────────────────────────────────────────────────────

export const DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"] as const;

export function slotToCell(
  slotIndex: number,
  periodsPerDay = 8
): { dayIndex: number; period: number } {
  return {
    dayIndex: Math.floor(slotIndex / periodsPerDay),
    period: slotIndex % periodsPerDay,
  };
}

export function buildGrid(
  gridData: GridData,
  periodsPerDay = 8,
  daysPerWeek = 5
): (TimetableEvent[] | null)[][] {
  const grid: (TimetableEvent[] | null)[][] = Array.from(
    { length: daysPerWeek },
    () => Array(periodsPerDay).fill(null)
  );
  for (const [slotStr, events] of Object.entries(gridData)) {
    const slot = parseInt(slotStr, 10);
    const { dayIndex, period } = slotToCell(slot, periodsPerDay);
    if (dayIndex < daysPerWeek && period < periodsPerDay) {
      grid[dayIndex][period] = events;
    }
  }
  return grid;
}

export function periodToTime(period: number): string {
  const hour = 8 + period;
  return `${hour.toString().padStart(2, "0")}:00`;
}

export function countConflicts(section: SectionEntry): number {
  let n = 0;
  for (const events of Object.values(section.dto.grid_data)) {
    for (const e of events) if (e.conflict) n++;
  }
  return n;
}
