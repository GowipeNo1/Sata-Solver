"use client";

import { useEffect, useState, useMemo, Fragment, useCallback } from "react";
import { DAYS, TimetableData, AcademicProfile, Faculty } from "@/types/timetable";

// ─── Interfaces ──────────────────────────────────────────────────────────────

interface Instance {
  id: string;
  slots: number[];
  room_id: string;
  course_code: string;
  course_name: string;
  instructors: string[];
  cohorts: string[];
  is_elective: boolean;
  start_slot: number;
  duration: number;
}

interface Assignment {
  start_slot: number;
  end_slot: number;
  room_id: string;
}

interface PendingMove {
  instId: string;
  course_code: string;
  text: string;
}

interface ToastMessage {
  id: string;
  message: string;
  type: "success" | "error" | "warning" | "info";
}

interface OccupancyMaps {
  so: Record<string, Record<number, string[]>>;
  fo: Record<string, Record<number, string[]>>;
  ro: Record<string, Record<number, string[]>>;
}

// ──────────────────────────────────────────────────────────────────────────────

const API_URL = (process.env.NEXT_PUBLIC_API_URL || "").replace(/\/$/, "");
const HOME_DEPARTMENT = "CSE-ETECH";

export default function EditorPage() {
  // Database loaded states
  const [db, setDb] = useState<TimetableData | null>(null);
  const [sectionsList, setSectionsList] = useState<string[]>([]);
  const [selectedSection, setSelectedSection] = useState<string>("");
  const [filterDegree, setFilterDegree] = useState<string>("all");
  const [filterYear, setFilterYear] = useState<string>("all");

  // Editor assignments & instances states
  const [instances, setInstances] = useState<Record<string, Instance>>({});
  const [originalAssignments, setOriginalAssignments] = useState<Record<string, Assignment>>({});
  const [currentAssignments, setCurrentAssignments] = useState<Record<string, Assignment>>({});
  const [pendingMoves, setPendingMoves] = useState<PendingMove[]>([]);

  // Undo/Redo history stacks
  const [undoStack, setUndoStack] = useState<Record<string, Assignment>[]>([]);
  const [redoStack, setRedoStack] = useState<Record<string, Assignment>[]>([]);

  // Active dragging states
  const [draggingInstId, setDraggingInstId] = useState<string | null>(null);
  const [dragOverSlot, setDragOverSlot] = useState<number | null>(null);
  const [dragIsValid, setDragIsValid] = useState<boolean>(true);

  // Notifications (Toasts)
  const [toasts, setToasts] = useState<ToastMessage[]>([]);
  const [isSaving, setIsSaving] = useState<boolean>(false);

  // ─── Other-Dept Faculty Limit ───────────────────────────────────────────────
  const [academicProfile, setAcademicProfile] = useState<AcademicProfile | null>(null);
  const [subjectLimits, setSubjectLimits] = useState<Record<string, number>>({});
  const [isResolving, setIsResolving] = useState<boolean>(false);
  const [saveAttempt, setSaveAttempt] = useState<number>(0);

  // ─── Initial Load ───────────────────────────────────────────────────────────

  useEffect(() => {
    async function loadData() {
      try {
        const response = await fetch(`${API_URL}/api/schedule`);
        if (!response.ok) throw new Error("Failed to fetch schedule data");
        const ttData = await response.json();
        setDb(ttData);
        setSectionsList(Object.keys(ttData.sections).sort());

        // Reconstruct event instances from section grid data right here!
        const insts: Record<string, Instance> = {};
        const origAssigns: Record<string, Assignment> = {};

        for (const secId in ttData.sections) {
          const grid = ttData.sections[secId].dto.grid_data;
          for (const slotStr in grid) {
            const slot = parseInt(slotStr, 10);
            const evts = grid[slotStr];
            for (const ev of evts) {
              if (!ev || !ev.event_id) continue;
              const id = ev.event_id;
              if (!insts[id]) {
                insts[id] = {
                  id: id,
                  slots: [],
                  room_id: ev.room_assigned,
                  course_code: ev.course_code,
                  course_name: ev.course_name,
                  instructors: [],
                  cohorts: [],
                  is_elective: ev.is_elective || false,
                  start_slot: -1,
                  duration: 0,
                };
              }
              if (!insts[id].slots.includes(slot)) {
                insts[id].slots.push(slot);
              }

              // Accumulate cohorts and instructors
              if (ev.cohorts) {
                ev.cohorts.forEach((c: string) => {
                  if (!insts[id].cohorts.includes(c)) insts[id].cohorts.push(c);
                });
              } else if (!insts[id].cohorts.includes(secId)) {
                insts[id].cohorts.push(secId);
              }

              if (ev.instructors) {
                ev.instructors.forEach((f: string) => {
                  if (!insts[id].instructors.includes(f)) insts[id].instructors.push(f);
                });
              }
            }
          }
        }

        // Sort slot arrays and calculate start_slot and duration
        for (const id in insts) {
          const inst = insts[id];
          inst.slots.sort((a, b) => a - b);
          inst.start_slot = inst.slots[0];
          inst.duration = inst.slots.length;

          // Backup original assignments
          origAssigns[id] = {
            start_slot: inst.start_slot,
            end_slot: inst.start_slot + inst.duration,
            room_id: inst.room_id,
          };
        }

        setInstances(insts);
        setOriginalAssignments(origAssigns);
        setCurrentAssignments(JSON.parse(JSON.stringify(origAssigns)));
      } catch (err) {
        showToast("Failed to load timetable database.", "error");
        console.error("DataLoader error:", err);
      }
    }
    loadData();
  }, []);

  // ─── Load Academic Profile (for faculty department data) ────────────────────

  useEffect(() => {
    async function loadProfile() {
      try {
        const response = await fetch(`${API_URL}/api/profile`);
        if (!response.ok) throw new Error("Failed to fetch profile");
        const profile: AcademicProfile = await response.json();
        setAcademicProfile(profile);
        // Calculate initial other-dept limits per subject code
        const initialLimits: Record<string, number> = {};
        const teachingsByCode: Record<string, typeof profile.teachings> = {};
        (profile.teachings || []).forEach((t) => {
          if (!teachingsByCode[t.course_code]) teachingsByCode[t.course_code] = [];
          teachingsByCode[t.course_code].push(t);
        });

        for (const [courseCode, subjectTeachings] of Object.entries(teachingsByCode)) {
          const fidsInUse = new Set<string>();
          subjectTeachings.forEach((t) => {
            t.assigned_faculty_ids?.forEach((fid) => fidsInUse.add(fid));
          });

          let isOtherDept = false;
          const otherDeptTbdFids = new Set<string>();
          for (const fid of fidsInUse) {
            if (fid.startsWith("TBD_")) {
              const foundFac = profile.faculties?.find((f) => f.faculty_id === fid);
              if (foundFac && foundFac.department !== HOME_DEPARTMENT) {
                otherDeptTbdFids.add(fid);
                isOtherDept = true;
              }
            }
          }
          if (isOtherDept && otherDeptTbdFids.size > 0) {
            initialLimits[courseCode] = otherDeptTbdFids.size;
          }
        }
        setSubjectLimits(initialLimits);
      } catch (err) {
        console.error("Profile load error:", err);
      }
    }
    loadProfile();
  }, []);

  // ─── Occupancy maps computed dynamically on derived state changes ───────────

  const { sectionOccupancy, facultyOccupancy, roomOccupancy } = useMemo(() => {
    const so: Record<string, Record<number, string[]>> = {};
    const fo: Record<string, Record<number, string[]>> = {};
    const ro: Record<string, Record<number, string[]>> = {};

    if (Object.keys(instances).length === 0) {
      return { sectionOccupancy: so, facultyOccupancy: fo, roomOccupancy: ro };
    }

    for (const id in instances) {
      const inst = instances[id];
      const assign = currentAssignments[id];
      if (!assign) continue;

      const start = assign.start_slot;
      const dur = inst.duration;

      for (let s = start; s < start + dur; s++) {
        // Section indexing
        inst.cohorts.forEach((c) => {
          if (!so[c]) so[c] = {};
          if (!so[c][s]) so[c][s] = [];
          if (!so[c][s].includes(id)) so[c][s].push(id);
        });

        // Faculty indexing
        inst.instructors.forEach((f) => {
          if (!fo[f]) fo[f] = {};
          if (!fo[f][s]) fo[f][s] = [];
          if (!fo[f][s].includes(id)) fo[f][s].push(id);
        });

        // Room indexing
        const r = assign.room_id;
        if (r) {
          if (!ro[r]) ro[r] = {};
          if (!ro[r][s]) ro[r][s] = [];
          if (!ro[r][s].includes(id)) ro[r][s].push(id);
        }
      }
    }
    return { sectionOccupancy: so, facultyOccupancy: fo, roomOccupancy: ro };
  }, [currentAssignments, instances]);

  const filteredSections = useMemo(() => {
    return sectionsList.filter((secId) => {
      const isMTech = secId.includes("M.Tech");
      const isBTech = !isMTech;

      if (filterDegree === "btech" && !isBTech) return false;
      if (filterDegree === "mtech" && !isMTech) return false;

      const year = secId.substring(0, 2); // "Y1", "Y2", etc.
      if (filterYear !== "all" && year !== filterYear) return false;

      return true;
    });
  }, [sectionsList, filterDegree, filterYear]);

  const sectionSubjects = useMemo(() => {
    if (!selectedSection || Object.keys(instances).length === 0) return [];
    const subs: { code: string; name: string }[] = [];
    const seen = new Set<string>();

    Object.values(instances).forEach((inst) => {
      if (inst.cohorts.includes(selectedSection)) {
        if (!seen.has(inst.course_code)) {
          seen.add(inst.course_code);
          subs.push({ code: inst.course_code, name: inst.course_name });
        }
      }
    });

    return subs.sort((a, b) => a.code.localeCompare(b.code));
  }, [selectedSection, instances]);

  const emptyP1Days = useMemo(() => {
    if (!selectedSection) return [];
    const emptyDays: string[] = [];
    for (let d = 0; d < 5; d++) {
      const slotId = d * 8;
      const events = (sectionOccupancy[selectedSection] && sectionOccupancy[selectedSection][slotId]) || [];
      if (events.length === 0) {
        emptyDays.push(DAYS[d]);
      }
    }
    return emptyDays;
  }, [selectedSection, sectionOccupancy]);

  // ─── Other-Dept Faculty Computations ──────────────────────────────────────────

  const otherDeptSubjects = useMemo(() => {
    if (!academicProfile || !academicProfile.teachings || !academicProfile.faculties) return [];
    const subjectsMap: Record<string, {
      courseCode: string;
      courseName: string;
      department: string;
      totalSections: number;
      currentLimit: number;
    }> = {};

    // Group teachings by course_code
    const teachingsByCode: Record<string, typeof academicProfile.teachings> = {};
    academicProfile.teachings.forEach((t) => {
      if (!teachingsByCode[t.course_code]) teachingsByCode[t.course_code] = [];
      teachingsByCode[t.course_code].push(t);
    });

    for (const [courseCode, subjectTeachings] of Object.entries(teachingsByCode)) {
      const fidsInUse = new Set<string>();
      subjectTeachings.forEach((t) => {
        t.assigned_faculty_ids?.forEach((fid) => fidsInUse.add(fid));
      });

      let deptName: string | null = null;
      const otherDeptTbdFids = new Set<string>();

      for (const fid of fidsInUse) {
        if (fid.startsWith("TBD_")) {
          const foundFac = academicProfile.faculties.find((f) => f.faculty_id === fid);
          if (foundFac && foundFac.department !== HOME_DEPARTMENT) {
            otherDeptTbdFids.add(fid);
            deptName = foundFac.department;
          }
        }
      }

      if (otherDeptTbdFids.size > 0 && deptName) {
        const subInfo = academicProfile.subjects?.find((s) => s.course_code === courseCode);
        const courseName = subInfo?.course_name || courseCode;
        subjectsMap[courseCode] = {
          courseCode,
          courseName,
          department: deptName,
          totalSections: subjectTeachings.length,
          currentLimit: otherDeptTbdFids.size,
        };
      }
    }
    return Object.values(subjectsMap).sort((a, b) => a.courseCode.localeCompare(b.courseCode));
  }, [academicProfile]);

  async function handleApplyFacultyLimit() {
    if (isResolving) return;

    if (hasChanges) {
      const proceed = window.confirm(
        "You have unsaved edits in the timetable editor. Applying the faculty limit will discard them and re-solve the entire timetable.\n\nContinue?"
      );
      if (!proceed) return;
    }

    setIsResolving(true);
    showToast("🔄 Applying faculty limits and re-solving timetable...", "info");

    try {
      const response = await fetch(`${API_URL}/api/profile/faculty-limit`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ subject_limits: subjectLimits }),
      });

      if (!response.ok) {
        const err = await response.json().catch(() => ({ detail: "Unknown error" }));
        throw new Error(err.detail || "Failed to apply faculty limits");
      }

      const result = await response.json();
      showToast(`✅ ${result.message}`, "success");

      // Reload timetable data
      const ttResponse = await fetch(`${API_URL}/api/schedule`);
      if (ttResponse.ok) {
        const ttData = await ttResponse.json();
        setDb(ttData);
        setSectionsList(Object.keys(ttData.sections).sort());

        // Re-reconstruct instances
        const insts: Record<string, Instance> = {};
        const origAssigns: Record<string, Assignment> = {};
        for (const secId in ttData.sections) {
          const grid = ttData.sections[secId].dto.grid_data;
          for (const slotStr in grid) {
            const slot = parseInt(slotStr, 10);
            const evts = grid[slotStr];
            for (const ev of evts) {
              if (!ev || !ev.event_id) continue;
              const id = ev.event_id;
              if (!insts[id]) {
                insts[id] = {
                  id, slots: [], room_id: ev.room_assigned, course_code: ev.course_code,
                  course_name: ev.course_name, instructors: [], cohorts: [],
                  is_elective: ev.is_elective || false, start_slot: -1, duration: 0,
                };
              }
              if (!insts[id].slots.includes(slot)) insts[id].slots.push(slot);
              if (ev.cohorts) {
                ev.cohorts.forEach((c: string) => { if (!insts[id].cohorts.includes(c)) insts[id].cohorts.push(c); });
              } else if (!insts[id].cohorts.includes(secId)) {
                insts[id].cohorts.push(secId);
              }
              if (ev.instructors) {
                ev.instructors.forEach((f: string) => { if (!insts[id].instructors.includes(f)) insts[id].instructors.push(f); });
              }
            }
          }
        }
        for (const id in insts) {
          const inst = insts[id];
          inst.slots.sort((a, b) => a - b);
          inst.start_slot = inst.slots[0];
          inst.duration = inst.slots.length;
          origAssigns[id] = { start_slot: inst.start_slot, end_slot: inst.start_slot + inst.duration, room_id: inst.room_id };
        }
        setInstances(insts);
        setOriginalAssignments(origAssigns);
        setCurrentAssignments(JSON.parse(JSON.stringify(origAssigns)));
        setPendingMoves([]);
        setUndoStack([]);
        setRedoStack([]);
      }

      // Reload profile
      const profResponse = await fetch(`${API_URL}/api/profile`);
      if (profResponse.ok) {
        const profile: AcademicProfile = await profResponse.json();
        setAcademicProfile(profile);
        const initialLimits: Record<string, number> = {};
        
        const teachingsByCode: Record<string, typeof profile.teachings> = {};
        (profile.teachings || []).forEach((t) => {
          if (!teachingsByCode[t.course_code]) teachingsByCode[t.course_code] = [];
          teachingsByCode[t.course_code].push(t);
        });

        for (const [courseCode, subjectTeachings] of Object.entries(teachingsByCode)) {
          const fidsInUse = new Set<string>();
          subjectTeachings.forEach((t) => {
            t.assigned_faculty_ids?.forEach((fid) => fidsInUse.add(fid));
          });

          let isOtherDept = false;
          const otherDeptTbdFids = new Set<string>();
          for (const fid of fidsInUse) {
            if (fid.startsWith("TBD_")) {
              const foundFac = profile.faculties?.find((f) => f.faculty_id === fid);
              if (foundFac && foundFac.department !== HOME_DEPARTMENT) {
                otherDeptTbdFids.add(fid);
                isOtherDept = true;
              }
            }
          }
          if (isOtherDept && otherDeptTbdFids.size > 0) {
            initialLimits[courseCode] = otherDeptTbdFids.size;
          }
        }
        setSubjectLimits(initialLimits);
      }
    } catch (err: any) {
      showToast(`❌ ${err.message || "Failed to apply faculty limits"}`, "error");
      console.error("Faculty limit error:", err);
    } finally {
      setIsResolving(false);
    }
  }

  // ─── Toast Notifications Helper ─────────────────────────────────────────────

  const showToast = (message: string, type: ToastMessage["type"] = "success") => {
    const id = Math.random().toString(36).substring(2, 9);
    setToasts((prev) => [...prev, { id, message, type }]);
    setTimeout(() => {
      setToasts((prev) => prev.filter((t) => t.id !== id));
    }, 4500);
  };

  // ─── Helper Functions ───────────────────────────────────────────────────────

  function getSectionEventsAtSlot(secId: string, slotId: number): string[] {
    return (sectionOccupancy[secId] && sectionOccupancy[secId][slotId]) || [];
  }

  function isCohortCollision(instIdA: string, instIdB: string): boolean {
    const instA = instances[instIdA];
    const instB = instances[instIdB];
    if (!instA || !instB) return false;

    // Parallel electives (student chooses one) do not collide
    if (instA.is_elective && instB.is_elective) return false;
    if (instA.course_code === instB.course_code) return false;
    if (instA.course_code.startsWith("26LCA") && instB.course_code.startsWith("26LCA")) return false;

    return true;
  }

  function getColorClass(inst: Instance) {
    const code = inst.course_code.toUpperCase();
    const name = inst.course_name.toLowerCase();

    const keywords = [
      "library", "seminar", "project", "placement", "career", "guidance",
      "connect", "reasoning", "skill", "ethics", "art", "nss", "ncc", "yoga",
    ];
    if (keywords.some((kw) => name.includes(kw) || code.includes(kw.toUpperCase()))) {
      return "color-namesake";
    }
    if (code.endsWith("J") || name.includes("joint") || name.includes("j-")) {
      return "color-joint";
    }
    if (code.endsWith("P") || name.includes("lab") || name.includes("practice")) {
      return "color-lab";
    }
    return "color-theory";
  }

  // Transitively find all related parallel electives and joint classes
  function getRelatedInstances(startInstId: string): string[] {
    const queue = [startInstId];
    const related = [startInstId];
    const startInst = instances[startInstId];
    if (!startInst) return [];

    const originalStartSlot = originalAssignments[startInstId]?.start_slot ?? 0;
    const originalStartDay = Math.floor(originalStartSlot / 8);
    const originalStartPeriod = originalStartSlot % 8;

    while (queue.length > 0) {
      const currentId = queue.shift()!;
      const currentInst = instances[currentId];
      if (!currentInst) continue;

      for (const otherId in instances) {
        if (related.includes(otherId)) continue;
        const other = instances[otherId];
        const otherOrigSlot = originalAssignments[otherId]?.start_slot ?? 0;
        const otherOrigDay = Math.floor(otherOrigSlot / 8);
        const otherOrigPeriod = otherOrigSlot % 8;

        // Only sync if they were originally scheduled at the exact same slot day/period
        const isSameOrigTime = otherOrigDay === originalStartDay && otherOrigPeriod === originalStartPeriod;

        if (isSameOrigTime) {
          const isSameCourse = other.course_code === startInst.course_code;

          let isParallelElective = false;
          if (currentId.startsWith("inst_elective_evt_") && otherId.startsWith("inst_elective_evt_")) {
            const shareCohort = currentInst.cohorts.some((c) => other.cohorts.includes(c));
            if (shareCohort) isParallelElective = true;
          }

          const isLCA = currentInst.course_code.startsWith("26LCA") && other.course_code.startsWith("26LCA");

          if (isSameCourse || isParallelElective || isLCA) {
            related.push(otherId);
            queue.push(otherId);
          }
        }
      }
    }
    return related;
  }

  // ─── Conflict Checking Logic ────────────────────────────────────────────────

  function checkMoveConflicts(instId: string, targetStartSlot: number) {
    const inst = instances[instId];
    const dur = inst.duration;
    const hardErrors: string[] = [];
    const warnings: string[] = [];

    // Check if moving this class away from its current P1 slot leaves it empty
    const oldStart = currentAssignments[instId]?.start_slot;
    if (oldStart !== undefined && oldStart >= 0 && oldStart % 8 === 0) {
      if (targetStartSlot !== oldStart) {
        const day = Math.floor(oldStart / 8);
        let otherClassesExist = false;
        
        inst.cohorts.forEach((c) => {
          const busy = sectionOccupancy[c]?.[oldStart] || [];
          const related = getRelatedInstances(instId);
          const activeOthers = busy.filter((oid) => !related.includes(oid));
          if (activeOthers.length > 0) {
            otherClassesExist = true;
          }
        });
        
        if (!otherClassesExist) {
          warnings.push(
            `Rescheduling leaves Period 1 (first hour) empty on ${DAYS[day]}. First hour of class must be filled for everyone.`
          );
        }
      }
    }

    // 1. Check day boundary: All periods must belong to the same day
    const targetDay = Math.floor(targetStartSlot / 8);
    for (let s = targetStartSlot; s < targetStartSlot + dur; s++) {
      if (Math.floor(s / 8) !== targetDay) {
        hardErrors.push("Reschedule crosses day boundaries.");
        return { hardErrors, warnings };
      }
    }

    // 2. Check Lunch break (Period index 4)
    for (let s = targetStartSlot; s < targetStartSlot + dur; s++) {
      if (s % 8 === 4) {
        hardErrors.push("Reschedule overlaps with the blocked Lunch Period.");
        return { hardErrors, warnings };
      }
    }

    // 3. Check Morning break (between Period index 1 and 2)
    const startPeriod = targetStartSlot % 8;
    if (startPeriod <= 1 && startPeriod + dur - 1 >= 2) {
      hardErrors.push("Reschedule crosses morning break. Continuous lab periods must not be split.");
      return { hardErrors, warnings };
    }

    // 4. Resource collision audit
    for (let s = targetStartSlot; s < targetStartSlot + dur; s++) {
      // Cohort booking
      inst.cohorts.forEach((c) => {
        const busy = sectionOccupancy[c]?.[s];
        if (busy) {
          busy.forEach((otherId) => {
            if (otherId !== instId) {
              if (isCohortCollision(instId, otherId)) {
                const other = instances[otherId];
                warnings.push(
                  `Section ${c} is already scheduled for ${other.course_code} (${other.course_name}) [Conflict: ${inst.course_code} vs ${other.course_code}].`
                );
              }
            }
          });
        }
      });

      // Faculty booking
      inst.instructors.forEach((f) => {
        const busy = facultyOccupancy[f]?.[s];
        if (busy) {
          busy.forEach((otherId) => {
            if (otherId !== instId) {
              const other = instances[otherId];
              if (other && inst.course_code === other.course_code) {
                return;
              }
              warnings.push(
                `Instructor ${f} is already teaching ${other ? other.course_code : "another class"} for Section ${other ? other.cohorts.join(", ") : "unknown"}.`
              );
            }
          });
        }
      });

      // Room booking
      const r = currentAssignments[instId]?.room_id;
      if (r) {
        const busy = roomOccupancy[r]?.[s];
        if (busy) {
          busy.forEach((otherId) => {
            if (otherId !== instId) {
              const other = instances[otherId];
              if (r.includes("/")) {
                return;
              }
              warnings.push(
                `Room ${r.replace("_Y4", "")} is already occupied by ${other ? other.course_code : "another class"} for Section ${other ? other.cohorts.join(", ") : "unknown"}.`
              );
            }
          });
        }
      }
    }

    return { hardErrors, warnings };
  }

  function checkConflictsForCard(instId: string, startSlot: number): string[] {
    const inst = instances[instId];
    if (!inst) return [];
    const dur = inst.duration;
    const conflicts: string[] = [];

    const isY4 = (cohorts: string[]) => cohorts.some(c => c.startsWith("Y4") || c.includes("Y4"));
    const instIsY4 = isY4(inst.cohorts);

    for (let s = startSlot; s < startSlot + dur; s++) {
      // Cohort check
      inst.cohorts.forEach((c) => {
        const busy = sectionOccupancy[c]?.[s];
        if (busy && busy.length > 1) {
          busy.forEach((otherId) => {
            if (otherId !== instId) {
              if (isCohortCollision(instId, otherId)) {
                const other = instances[otherId];
                conflicts.push(`Cohort ${c} double booked: ${inst.course_code} vs ${other.course_code}`);
              }
            }
          });
        }
      });

      // Faculty check
      inst.instructors.forEach((f) => {
        const busy = facultyOccupancy[f]?.[s];
        if (busy && busy.length > 1) {
          busy.forEach((otherId) => {
            if (otherId !== instId) {
              const other = instances[otherId];
              if (other) {
                const otherIsY4 = isY4(other.cohorts);
                if (instIsY4 === otherIsY4) {
                  if (inst.course_code === other.course_code) {
                    return;
                  }
                  conflicts.push(`Faculty ${f} double booked: ${inst.course_code} vs ${other.course_code}`);
                }
              }
            }
          });
        }
      });

      // Room check
      const r = currentAssignments[instId]?.room_id;
      if (r) {
        const busy = roomOccupancy[r]?.[s];
        if (busy && busy.length > 1) {
          busy.forEach((otherId) => {
            if (otherId !== instId) {
              const other = instances[otherId];
              if (other) {
                const otherIsY4 = isY4(other.cohorts);
                if (instIsY4 === otherIsY4) {
                  if (r.includes("/")) {
                    return;
                  }
                  conflicts.push(`Room ${r.replace("_Y4", "")} double booked: ${inst.course_code} vs ${other.course_code}`);
                }
              }
            }
          });
        }
      }
    }

    return conflicts;
  }

  function getConflictingInstances(instId: string, targetStartSlot: number): string[] {
    const inst = instances[instId];
    if (!inst) return [];
    const dur = inst.duration;
    const blockers = new Set<string>();

    const isY4 = (cohorts: string[]) => cohorts.some(c => c.startsWith("Y4") || c.includes("Y4"));
    const instIsY4 = isY4(inst.cohorts);

    for (let s = targetStartSlot; s < targetStartSlot + dur; s++) {
      inst.cohorts.forEach((c) => {
        const busy = sectionOccupancy[c]?.[s];
        if (busy) {
          busy.forEach((otherId) => {
            if (otherId !== instId) {
              if (isCohortCollision(instId, otherId)) blockers.add(otherId);
            }
          });
        }
      });

      inst.instructors.forEach((f) => {
        const busy = facultyOccupancy[f]?.[s];
        if (busy) {
          busy.forEach((otherId) => {
            if (otherId !== instId) {
              const other = instances[otherId];
              if (other) {
                const otherIsY4 = isY4(other.cohorts);
                if (instIsY4 === otherIsY4) {
                  if (inst.course_code === other.course_code) {
                    return;
                  }
                  blockers.add(otherId);
                }
              }
            }
          });
        }
      });

      const r = currentAssignments[instId]?.room_id;
      if (r) {
        const busy = roomOccupancy[r]?.[s];
        if (busy) {
          busy.forEach((otherId) => {
            if (otherId !== instId) {
              const other = instances[otherId];
              if (other) {
                const otherIsY4 = isY4(other.cohorts);
                if (instIsY4 === otherIsY4) {
                  if (r.includes("/")) {
                    return;
                  }
                  blockers.add(otherId);
                }
              }
            }
          });
        }
      }
    }

    return Array.from(blockers);
  }

  // ─── Backtracking DFS Cascade Resolver ──────────────────────────────────────

  function buildOccupancyFromAssignments(assignments: Record<string, Assignment>) {
    const so: Record<string, Record<number, string[]>> = {};
    const fo: Record<string, Record<number, string[]>> = {};
    const ro: Record<string, Record<number, string[]>> = {};

    for (const id in instances) {
      const inst = instances[id];
      const assign = assignments[id];
      if (!assign) continue;
      const start = assign.start_slot;
      if (start < 0) continue; // sentinel for temporarily pulled
      const dur = inst.duration;

      for (let s = start; s < start + dur; s++) {
        inst.cohorts.forEach((c) => {
          if (!so[c]) so[c] = {};
          if (!so[c][s]) so[c][s] = [];
          so[c][s].push(id);
        });
        inst.instructors.forEach((f) => {
          if (!fo[f]) fo[f] = {};
          if (!fo[f][s]) fo[f][s] = [];
          fo[f][s].push(id);
        });
        const r = assign.room_id;
        if (r) {
          if (!ro[r]) ro[r] = {};
          if (!ro[r][s]) ro[r][s] = [];
          ro[r][s].push(id);
        }
      }
    }
    return { so, fo, ro };
  }

  function getConflictsInState(
    instId: string,
    slot: number,
    assignments: Record<string, Assignment>,
    occ: OccupancyMaps,
    excludeIds = new Set<string>()
  ): string[] {
    const inst = instances[instId];
    const dur = inst.duration;
    const { so, fo, ro } = occ;
    const blockers = new Set<string>();

    for (let s = slot; s < slot + dur; s++) {
      inst.cohorts.forEach((c) => {
        ((so[c] || {})[s] || []).forEach((oid: string) => {
          if (oid === instId || excludeIds.has(oid)) return;
          if (instId.startsWith("inst_elective_evt_") && oid.startsWith("inst_elective_evt_")) return;
          if (isCohortCollision(instId, oid)) blockers.add(oid);
        });
      });
      inst.instructors.forEach((f) => {
        ((fo[f] || {})[s] || []).forEach((oid: string) => {
          if (oid !== instId && !excludeIds.has(oid)) {
            const other = instances[oid];
            if (other && inst.course_code === other.course_code) return;
            blockers.add(oid);
          }
        });
      });
      const r = assignments[instId]?.room_id;
      if (r) {
        ((ro[r] || {})[s] || []).forEach((oid: string) => {
          if (oid !== instId && !excludeIds.has(oid)) {
            if (r.includes("/")) return;
            blockers.add(oid);
          }
        });
      }
    }
    return Array.from(blockers);
  }

  function findFreeSlotForGroup(
    group: string[],
    preferredDay: number,
    assignments: Record<string, Assignment>
  ): number | null {
    const lead = group[0];
    const inst = instances[lead];
    const groupSet = new Set(group);

    // Temporarily pull the group out so they don't self-conflict
    const saved: Record<string, number> = {};
    group.forEach((gid) => {
      saved[gid] = assignments[gid].start_slot;
      assignments[gid] = { ...assignments[gid], start_slot: -1, end_slot: -1 };
    });

    const occ = buildOccupancyFromAssignments(assignments);

    // Search order: preferred day first, then Monday–Friday
    const dayOrder = [preferredDay];
    for (let d = 0; d < 5; d++) {
      if (d !== preferredDay) dayOrder.push(d);
    }

    let foundSlot: number | null = null;
    outer: for (const day of dayOrder) {
      for (let period = 0; period < 8; period++) {
        if (period === 4) continue; // lunch
        const slot = day * 8 + period;
        const startPeriod = slot % 8;
        if (startPeriod <= 1 && startPeriod + inst.duration - 1 >= 2) {
          continue; // morning break
        }
        let fits = true;
        for (let s = slot; s < slot + inst.duration; s++) {
          if (Math.floor(s / 8) !== day || s % 8 === 4) {
            fits = false;
            break;
          }
        }
        if (!fits) continue;
        if (getConflictsInState(lead, slot, assignments, occ, groupSet).length === 0) {
          foundSlot = slot;
          break outer;
        }
      }
    }

    // Restore group
    group.forEach((gid) => {
      assignments[gid] = {
        ...assignments[gid],
        start_slot: saved[gid],
        end_slot: saved[gid] + instances[gid].duration,
      };
    });

    return foundSlot;
  }

  function cascadeResolveGlobal(primaryInstId: string, targetSlot: number) {
    const MAX_NODES = 1000;
    let nodeCount = 0;

    const workingAssignments = JSON.parse(JSON.stringify(currentAssignments)) as Record<string, Assignment>;
    const pathAssignments = new Map<string, number>(); // groupLeadId -> slot

    // Precalculate groups for all instances
    const instanceGroups: Record<string, string[]> = {};
    for (const id in instances) {
      if (!instanceGroups[id]) {
        const grp = getRelatedInstances(id);
        grp.forEach((mId) => {
          instanceGroups[mId] = grp;
        });
      }
    }

    function isValidSlot(instId: string, slot: number) {
      const dur = instances[instId].duration;
      const day = Math.floor(slot / 8);
      const startPeriod = slot % 8;
      if (startPeriod <= 1 && startPeriod + dur - 1 >= 2) {
        return false; // crosses morning break
      }
      for (let s = slot; s < slot + dur; s++) {
        if (Math.floor(s / 8) !== day || s % 8 === 4) {
          return false;
        }
      }
      return true;
    }

    function getGroupConflicts(group: string[], slot: number, currentAssigns: Record<string, Assignment>) {
      const groupSet = new Set(group);
      const conflicts = new Set<string>();

      // Temporarily set start slots for this group
      const savedSlots: Record<string, number> = {};
      group.forEach((gid) => {
        savedSlots[gid] = currentAssigns[gid].start_slot;
        currentAssigns[gid].start_slot = slot;
        currentAssigns[gid].end_slot = slot + instances[gid].duration;
      });

      const occ = buildOccupancyFromAssignments(currentAssigns);

      for (const memberId of group) {
        const dur = instances[memberId].duration;
        for (let s = slot; s < slot + dur; s++) {
          // Check cohort
          instances[memberId].cohorts.forEach((c) => {
            const busy = (occ.so[c] || {})[s] || [];
            busy.forEach((oid: string) => {
              if (groupSet.has(oid)) return;
              if (isCohortCollision(memberId, oid)) {
                conflicts.add(oid);
              }
            });
          });

          // Check faculty
          instances[memberId].instructors.forEach((f) => {
            const busy = (occ.fo[f] || {})[s] || [];
            busy.forEach((oid: string) => {
              if (!groupSet.has(oid)) conflicts.add(oid);
            });
          });

          // Check room
          const r = currentAssigns[memberId]?.room_id;
          if (r) {
            const busy = (occ.ro[r] || {})[s] || [];
            busy.forEach((oid: string) => {
              if (!groupSet.has(oid)) conflicts.add(oid);
            });
          }
        }
      }

      // Restore slots
      group.forEach((gid) => {
        currentAssigns[gid].start_slot = savedSlots[gid];
        currentAssigns[gid].end_slot = savedSlots[gid] + instances[gid].duration;
      });

      const conflictLeads = new Set<string>();
      conflicts.forEach((oid) => {
        const g = instanceGroups[oid];
        if (g && g.length > 0) {
          conflictLeads.add(g[0]);
        }
      });

      return Array.from(conflictLeads).map((lead) => instanceGroups[lead]);
    }

    function backtrack(pending: string[][]): boolean {
      nodeCount++;
      if (nodeCount > MAX_NODES) return false;

      if (pending.length === 0) return true; // Resolved successfully!

      const currentGroup = pending[0];
      const leadId = currentGroup[0];

      // CRITICAL: The user's manually dragged/changed class (primaryLead) is the absolute priority!
      // It is frozen at the targetSlot and must NEVER be rescheduled or relocated by the auto-resolver.
      if (leadId === primaryLead) {
        return false;
      }

      const currentOldSlot = currentAssignments[leadId].start_slot;
      const originalSlot = originalAssignments[leadId].start_slot;

      // Generate candidates
      interface Candidate {
        slot: number;
        conflicts: string[][];
        conflictCount: number;
      }
      const candidates: Candidate[] = [];
      for (let slot = 0; slot < 40; slot++) {
        if (!isValidSlot(leadId, slot)) continue;
        if (pathAssignments.get(leadId) === slot) continue; // cyclic avoid

        const conflicts = getGroupConflicts(currentGroup, slot, workingAssignments);
        
        // If conflicts contains the frozen primary group, this candidate is invalid!
        if (conflicts.some((cGrp) => cGrp[0] === primaryLead)) {
          continue;
        }

        candidates.push({ slot, conflicts, conflictCount: conflicts.length });
      }

      // Sort: min conflicts, then prefer original slot, then same day
      const currentDay = Math.floor(currentOldSlot / 8);
      candidates.sort((a, b) => {
        if (a.conflictCount !== b.conflictCount) {
          return a.conflictCount - b.conflictCount;
        }
        if (a.slot === originalSlot) return -1;
        if (b.slot === originalSlot) return 1;
        const aDayDiff = Math.abs(Math.floor(a.slot / 8) - currentDay);
        const bDayDiff = Math.abs(Math.floor(b.slot / 8) - currentDay);
        return aDayDiff - bDayDiff;
      });

      for (const cand of candidates) {
        // Place temporarily
        const saved: Record<string, number> = {};
        currentGroup.forEach((gid) => {
          saved[gid] = workingAssignments[gid].start_slot;
          workingAssignments[gid].start_slot = cand.slot;
          workingAssignments[gid].end_slot = cand.slot + instances[gid].duration;
        });

        pathAssignments.set(leadId, cand.slot);

        const nextPending = pending.slice(1);
        cand.conflicts.forEach((confGrp) => {
          const confLead = confGrp[0];
          if (!nextPending.some((g) => g[0] === confLead) && confLead !== leadId) {
            nextPending.push(confGrp);
          }
        });

        if (backtrack(nextPending)) return true;

        // Backtrack
        pathAssignments.delete(leadId);
        currentGroup.forEach((gid) => {
          workingAssignments[gid].start_slot = saved[gid];
          workingAssignments[gid].end_slot = saved[gid] + instances[gid].duration;
        });
      }

      return false;
    }

    const primaryGroup = instanceGroups[primaryInstId];
    const primaryLead = primaryGroup[0];

    if (!isValidSlot(primaryLead, targetSlot)) return null;

    const initialConflicts = getGroupConflicts(primaryGroup, targetSlot, workingAssignments);

    primaryGroup.forEach((gid) => {
      workingAssignments[gid].start_slot = targetSlot;
      workingAssignments[gid].end_slot = targetSlot + instances[gid].duration;
    });
    pathAssignments.set(primaryLead, targetSlot);

    if (backtrack(initialConflicts)) {
      interface Move {
        id: string;
        oldSlot: number;
        newSlot: number;
      }
      const allMoves: Move[] = [];
      for (const id in workingAssignments) {
        const old = currentAssignments[id].start_slot;
        const newSlot = workingAssignments[id].start_slot;
        if (old !== newSlot) {
          allMoves.push({ id, oldSlot: old, newSlot });
        }
      }
      return { workingAssignments, allMoves };
    }

    return null;
  }

  // ─── Auto Resolve Swaps fallbacks ───────────────────────────────────────────

  function tryAutoResolveConflicts(primaryInstId: string, targetSlot: number, vacatedSlot: number): boolean {
    const blockers = getConflictingInstances(primaryInstId, targetSlot);
    if (blockers.length === 0) return false;

    // Sync parallel blockers
    const blockerGroups: { lead: string; group: string[] }[] = [];
    const seenBlockers = new Set<string>();
    for (const blockerId of blockers) {
      if (seenBlockers.has(blockerId)) continue;
      const group = getRelatedInstances(blockerId);
      group.forEach((id) => seenBlockers.add(id));
      blockerGroups.push({ lead: blockerId, group });
    }

    // Validate if blocker groups can move to vacated slot
    const primaryGroup = getRelatedInstances(primaryInstId);
    for (const { group } of blockerGroups) {
      for (const id of group) {
        if (primaryGroup.includes(id)) continue;
        const { hardErrors } = checkMoveConflicts(id, vacatedSlot);
        if (hardErrors.length > 0) return false;
      }
    }

    // Apply Swap Atomically
    pushHistoryState();

    const nextAssignments = { ...currentAssignments };

    // 1. Move primary group
    primaryGroup.forEach((id) => {
      const old = nextAssignments[id].start_slot;
      nextAssignments[id].start_slot = targetSlot;
      nextAssignments[id].end_slot = targetSlot + instances[id].duration;
      logMoveState(id, old, targetSlot);
    });

    // 2. Move blocker groups
    const swappedCodes: string[] = [];
    for (const { lead, group } of blockerGroups) {
      const leadInst = instances[lead];
      const blockerOldSlot = nextAssignments[lead].start_slot;
      group.forEach((id) => {
        if (primaryGroup.includes(id)) return;
        nextAssignments[id].start_slot = vacatedSlot;
        nextAssignments[id].end_slot = vacatedSlot + instances[id].duration;
        logMoveState(id, blockerOldSlot, vacatedSlot);
      });
      swappedCodes.push(leadInst.course_code);
    }

    setCurrentAssignments(nextAssignments);
    const dayName = DAYS[Math.floor(targetSlot / 8)];
    const pNum = (targetSlot % 8) + 1;
    const vacDay = DAYS[Math.floor(vacatedSlot / 8)];
    const vacP = (vacatedSlot % 8) + 1;
    showToast(
      `✨ Auto-resolved: ${instances[primaryInstId]?.course_code} → ${dayName} P${pNum} · Swapped ${swappedCodes.join(", ")} → ${vacDay} P${vacP}`,
      "success"
    );

    return true;
  }

  // ─── Rescheduling Application ──────────────────────────────────────────────

  function logMoveState(instId: string, oldStart: number, newStartSlot: number) {
    const inst = instances[instId];
    if (!inst) return;
    const oldDay = DAYS[Math.floor(oldStart / 8)].substring(0, 3);
    const oldP = (oldStart % 8) + 1;
    const newDay = DAYS[Math.floor(newStartSlot / 8)].substring(0, 3);
    const newP = (newStartSlot % 8) + 1;

    setPendingMoves((prev) => {
      const filtered = prev.filter((m) => m.instId !== instId);
      const baseline = originalAssignments[instId]?.start_slot;
      
      // If the event has been returned to its original baseline slot, remove it from logs!
      if (newStartSlot === baseline) {
        return filtered;
      }
      
      return [
        ...filtered,
        {
          instId,
          course_code: inst.course_code,
          text: `${inst.course_code}: ${oldDay} P${oldP} → ${newDay} P${newP}`,
        },
      ];
    });
  }

  function applyMove(instId: string, newStartSlot: number, silent = false) {
    const inst = instances[instId];
    if (!inst) return;
    const oldStart = currentAssignments[instId].start_slot;

    const relatedInstances = getRelatedInstances(instId);

    let allHardErrors: string[] = [];
    let allWarnings: string[] = [];
    relatedInstances.forEach((id) => {
      const { hardErrors, warnings } = checkMoveConflicts(id, newStartSlot);
      allHardErrors = allHardErrors.concat(hardErrors);
      allWarnings = allWarnings.concat(warnings);
    });

    if (allHardErrors.length > 0) {
      showToast(
        "Cannot reschedule due to hard errors in synchronized sections:<br>" + allHardErrors.join("<br>"),
        "error"
      );
      return;
    }

    if (!silent && allWarnings.length > 0) {
      const uniqueWarnings = Array.from(new Set(allWarnings));
      showToast(
        "Rescheduled with conflicts:<br>" +
          uniqueWarnings.slice(0, 3).join("<br>") +
          (uniqueWarnings.length > 3 ? "<br>..." : ""),
        "warning"
      );
    }

    // Apply
    pushHistoryState();

    const nextAssignments = { ...currentAssignments };
    relatedInstances.forEach((id) => {
      const dur = instances[id].duration;
      nextAssignments[id].start_slot = newStartSlot;
      nextAssignments[id].end_slot = newStartSlot + dur;
      logMoveState(id, oldStart, newStartSlot);
    });

    setCurrentAssignments(nextAssignments);

    if (!silent && allWarnings.length === 0) {
      const dayName = DAYS[Math.floor(newStartSlot / 8)];
      const pNum = (newStartSlot % 8) + 1;
      showToast(`Rescheduled ${inst.course_code} to ${dayName} Period ${pNum} for all sections.`, "success");
    }
  }

  // ─── Undo / Redo Mechanics ──────────────────────────────────────────────────

  function pushHistoryState() {
    setUndoStack((prev) => [...prev, JSON.parse(JSON.stringify(currentAssignments))]);
    setRedoStack([]); // Clear redo stack on new action
  }

  function handleUndo() {
    if (undoStack.length === 0) return;
    const prev = undoStack[undoStack.length - 1];
    setUndoStack((prevStack) => prevStack.slice(0, -1));
    setRedoStack((prevStack) => [...prevStack, JSON.parse(JSON.stringify(currentAssignments))]);
    setCurrentAssignments(prev);

    // Reconstruct pending moves logs
    setPendingMoves(() => {
      const logs: PendingMove[] = [];
      for (const id in prev) {
        const orig = originalAssignments[id].start_slot;
        const cur = prev[id].start_slot;
        if (orig !== cur) {
          const inst = instances[id];
          const oldDay = DAYS[Math.floor(orig / 8)].substring(0, 3);
          const oldP = (orig % 8) + 1;
          const newDay = DAYS[Math.floor(cur / 8)].substring(0, 3);
          const newP = (cur % 8) + 1;
          logs.push({
            instId: id,
            course_code: inst.course_code,
            text: `${inst.course_code}: ${oldDay} P${oldP} → ${newDay} P${newP}`,
          });
        }
      }
      return logs;
    });

    showToast("Undo applied successfully.", "info");
  }

  function handleRedo() {
    if (redoStack.length === 0) return;
    const next = redoStack[redoStack.length - 1];
    setRedoStack((prevStack) => prevStack.slice(0, -1));
    setUndoStack((prevStack) => [...prevStack, JSON.parse(JSON.stringify(currentAssignments))]);
    setCurrentAssignments(next);

    // Reconstruct pending moves logs
    setPendingMoves(() => {
      const logs: PendingMove[] = [];
      for (const id in next) {
        const orig = originalAssignments[id].start_slot;
        const cur = next[id].start_slot;
        if (orig !== cur) {
          const inst = instances[id];
          const oldDay = DAYS[Math.floor(orig / 8)].substring(0, 3);
          const oldP = (orig % 8) + 1;
          const newDay = DAYS[Math.floor(cur / 8)].substring(0, 3);
          const newP = (cur % 8) + 1;
          logs.push({
            instId: id,
            course_code: inst.course_code,
            text: `${inst.course_code}: ${oldDay} P${oldP} → ${newDay} P${newP}`,
          });
        }
      }
      return logs;
    });

    showToast("Redo applied successfully.", "info");
  }

  function handleReset() {
    setCurrentAssignments(JSON.parse(JSON.stringify(originalAssignments)));
    setPendingMoves([]);
    setUndoStack([]);
    setRedoStack([]);
    showToast("All reschedules reset to baseline.", "warning");
  }

  // ─── Drag & Drop Event Handlers ─────────────────────────────────────────────

  function handleDragStart(e: React.DragEvent, instId: string) {
    e.dataTransfer.setData("text/plain", instId);
    setDraggingInstId(instId);
  }

  function handleDragEnd() {
    setDraggingInstId(null);
    setDragOverSlot(null);
  }

  function handleDragOver(e: React.DragEvent, slotId: number) {
    e.preventDefault();
    if (!draggingInstId) return;

    if (dragOverSlot !== slotId) {
      setDragOverSlot(slotId);
      const { hardErrors } = checkMoveConflicts(draggingInstId, slotId);
      setDragIsValid(hardErrors.length === 0);
    }
  }

  function handleDragLeave() {
    setDragOverSlot(null);
  }

  function handleDrop(e: React.DragEvent, slotId: number) {
    e.preventDefault();
    setDragOverSlot(null);

    const instId = e.dataTransfer.getData("text/plain");
    if (!instId) return;

    const { hardErrors, warnings } = checkMoveConflicts(instId, slotId);

    if (hardErrors.length > 0) {
      showToast("Cannot reschedule here:<br>" + hardErrors.join("<br>"), "error");
      return;
    }

    if (warnings.length > 0) {
      // 1. Try full global cascade DFS backtracking
      const cascadeResult = cascadeResolveGlobal(instId, slotId);
      if (cascadeResult) {
        pushHistoryState();

        const { workingAssignments, allMoves } = cascadeResult;
        const nextAssigns = { ...currentAssignments };
        for (const id in workingAssignments) {
          nextAssigns[id] = workingAssignments[id];
        }

        const loggedIds = new Set<string>();
        for (const { id, newSlot } of allMoves) {
          if (loggedIds.has(id)) continue;
          loggedIds.add(id);
          const orig = originalAssignments[id].start_slot;
          if (newSlot !== orig) logMoveState(id, orig, newSlot);
        }

        setCurrentAssignments(nextAssigns);
        const dayName = DAYS[Math.floor(slotId / 8)];
        const pNum = (slotId % 8) + 1;
        const movedCount = new Set(allMoves.map((m) => m.id)).size - getRelatedInstances(instId).length;

        showToast(
          `✨ Cascade resolved: ${instances[instId].course_code} → ${dayName} P${pNum}` +
            (movedCount > 0 ? `<br>Auto-relocated ${movedCount} conflicting class(es) globally.` : ""),
          "success"
        );
        return;
      }

      // 2. Cascade failed — try simple single-swap fallback
      const vacatedSlot = currentAssignments[instId].start_slot;
      const swapped = tryAutoResolveConflicts(instId, slotId, vacatedSlot);
      if (swapped) return;
    }

    // 3. Simple displacement
    applyMove(instId, slotId);
  }

  // ─── API Save pipeline integration ──────────────────────────────────────────

  async function saveRescheduledTimetable(customAssignments?: Record<string, Assignment>) {
    const MAX_SAVE_RETRIES = 5;
    setIsSaving(true);

    const activeAssignments = customAssignments ?? currentAssignments;

    for (let attempt = 1; attempt <= MAX_SAVE_RETRIES; attempt++) {
      setSaveAttempt(attempt);

      let response: Response;
      let data: {
        status: string;
        message?: string;
        conflict_instances?: string[];
        conflict_slot?: number | null;
      };
      try {
        response = await fetch(`${API_URL}/api/save`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(activeAssignments),
        });
        data = await response.json();
      } catch (err) {
        showToast("Server communication error.", "error");
        console.error("Save error:", err);
        setIsSaving(false);
        setSaveAttempt(0);
        return;
      }

      if (data.status === "success") {
        showToast("✅ Timetable saved and rebuilt throughout the system!", "success");
        setOriginalAssignments(JSON.parse(JSON.stringify(activeAssignments)));
        setPendingMoves([]);
        setUndoStack([]);
        setRedoStack([]);
        setIsSaving(false);
        setSaveAttempt(0);
        setTimeout(() => window.location.reload(), 1500);
        return;
      }

      // Save pipeline rejected — check for conflict pair
      const conflictIds = data.conflict_instances || [];
      const conflictSlot = data.conflict_slot;

      if (conflictIds.length === 2 && conflictSlot != null) {
        const [instA, instB] = conflictIds;
        
        // Prioritize: check which class was manually rescheduled by the user more recently
        // by auditing the pendingMoves stack. The one modified latest has priority.
        const indexA = pendingMoves.findIndex((m) => m.instId === instA);
        const indexB = pendingMoves.findIndex((m) => m.instId === instB);
        
        let displaceId = instB;
        
        if (indexA > indexB) {
          // instA is higher priority (rescheduled more recently), so displace instB
          displaceId = instB;
        } else if (indexB > indexA) {
          // instB is higher priority (rescheduled more recently), so displace instA
          displaceId = instA;
        }
        
        const groupToDisplace = getRelatedInstances(displaceId);
        const preferredDay = Math.floor(conflictSlot / 8);

        // Try to displace the lower-priority group to make space for the user's priority change
        const freeSlot = findFreeSlotForGroup(groupToDisplace, preferredDay, activeAssignments);

        if (freeSlot !== null && freeSlot !== conflictSlot) {
          showToast(
            `⚙️ Pipeline conflict: auto-relocating ${instances[displaceId]?.course_code || displaceId}…<br>Retrying save (${attempt}/${MAX_SAVE_RETRIES})`,
            "warning"
          );

          // Update current assignments in-place for the retry loop
          groupToDisplace.forEach((gid) => {
            const old = activeAssignments[gid].start_slot;
            activeAssignments[gid] = {
              ...activeAssignments[gid],
              start_slot: freeSlot,
              end_slot: freeSlot + instances[gid].duration,
            };
            logMoveState(gid, old, freeSlot);
          });

          setCurrentAssignments({ ...activeAssignments });
          // Loop continues next iteration to retry saving with updated assignments
        } else {
          showToast(
            `Save failed: pipeline collision on slot ${conflictSlot} and no free slot found.<br><small>${instA} vs ${instB}</small>`,
            "error"
          );
          setIsSaving(false);
          setSaveAttempt(0);
          return;
        }
      } else {
        showToast("Save failed: " + (data.message || "Unknown pipeline error"), "error");
        setIsSaving(false);
        setSaveAttempt(0);
        return;
      }
    }

    showToast(`Save failed after ${MAX_SAVE_RETRIES} attempts. Please resolve conflicts manually.`, "error");
    setIsSaving(false);
    setSaveAttempt(0);
  }

  // ─── Status Calculations ────────────────────────────────────────────────────

  const hasChanges = Object.keys(currentAssignments).some((id) => {
    return currentAssignments[id]?.start_slot !== originalAssignments[id]?.start_slot;
  });

  const sectionConflicts = selectedSection ? countSectionConflicts(selectedSection) : 0;
  const totalConflicts = countTotalConflicts();

  function countSectionConflicts(secId: string): number {
    let count = 0;
    const sectionInsts = new Set<string>();
    for (let slotId = 0; slotId < 40; slotId++) {
      getSectionEventsAtSlot(secId, slotId).forEach((id) => sectionInsts.add(id));
    }
    sectionInsts.forEach((id) => {
      const assign = currentAssignments[id];
      if (assign) {
        const conflicts = checkConflictsForCard(id, assign.start_slot);
        if (conflicts.length > 0) count++;
      }
    });
    return count;
  }

  function countTotalConflicts(): number {
    let count = 0;
    const counted = new Set<string>();
    for (const id in instances) {
      if (id.startsWith("inst_elective_evt_")) continue; // electives are parallel
      const assign = currentAssignments[id];
      if (assign) {
        const conflicts = checkConflictsForCard(id, assign.start_slot);
        if (conflicts.length > 0 && !counted.has(id)) {
          count++;
          counted.add(id);
        }
      }
    }
    return count;
  }

  // ─── JSX Rendering ─────────────────────────────────────────────────────────

  return (
    <main style={{ width: "100%", flex: 1, display: "flex", flexDirection: "column", background: "var(--bg-color)" }}>
      
      {/* ── Toast Notifications ────────────────────────────────────── */}
      <div className="toast" style={{ position: "fixed", bottom: "1.5rem", right: "1.5rem", zIndex: 9999, display: "flex", flexDirection: "column", gap: "0.5rem" }}>
        {toasts.map((t) => {
          const typeColor = t.type === "success" ? "var(--success)" : t.type === "error" ? "var(--danger)" : t.type === "warning" ? "var(--warning)" : "var(--accent2)";
          const icon = t.type === "success" ? "✅" : t.type === "error" ? "❌" : t.type === "warning" ? "⚠️" : "ℹ️";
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
              dangerouslySetInnerHTML={{ __html: `<span>${icon}</span> <div>${t.message}</div>` }}
            />
          );
        })}
      </div>

      {/* ── Toolbar ───────────────────────────────────────────────── */}
      <div
        className="glass"
        style={{
          display: "flex",
          alignItems: "center",
          gap: "0.75rem",
          padding: "0.75rem 1.5rem",
          borderBottom: "1px solid var(--border-color)",
          borderRadius: 0,
          background: "rgba(22, 27, 34, 0.95)",
          flexWrap: "wrap",
          zIndex: 40,
        }}
      >
        <span style={{ fontWeight: 700, color: "var(--text-heading)", marginRight: "auto", display: "flex", alignItems: "center", gap: "0.5rem" }}>
          <span>🗓️</span> SATA Timetable Editor
        </span>
        <button
          onClick={handleUndo}
          disabled={undoStack.length === 0}
          className="btn btn-ghost"
          style={{ fontSize: "0.8rem", padding: "0.35rem 0.8rem", opacity: undoStack.length === 0 ? 0.4 : 1 }}
        >
          ↩ Undo
        </button>
        <button
          onClick={handleRedo}
          disabled={redoStack.length === 0}
          className="btn btn-ghost"
          style={{ fontSize: "0.8rem", padding: "0.35rem 0.8rem", opacity: redoStack.length === 0 ? 0.4 : 1 }}
        >
          ↪ Redo
        </button>
        <button
          onClick={handleReset}
          disabled={!hasChanges}
          className="btn btn-ghost"
          style={{ fontSize: "0.8rem", padding: "0.35rem 0.8rem", opacity: !hasChanges ? 0.4 : 1 }}
        >
          🔄 Reset
        </button>
        <button
          onClick={() => saveRescheduledTimetable()}
          disabled={!hasChanges || isSaving}
          className="btn btn-primary"
          style={{ fontSize: "0.8rem", padding: "0.35rem 0.9rem" }}
        >
          {isSaving ? `💾 Saving (${saveAttempt}/5)...` : "💾 Save Changes"}
        </button>
      </div>

      {/* ── Workspace body ────────────────────────────────────────── */}
      <div style={{ display: "flex", flex: 1, overflow: "hidden", width: "100%" }}>
        
        {/* Sidebar */}
        <aside
          className="sidebar"
          style={{
            width: "300px",
            flexShrink: 0,
            borderRight: "1px solid var(--border-color)",
            padding: "1.5rem",
            overflowY: "auto",
            background: "var(--bg-subtle)",
            display: "flex",
            flexDirection: "column",
            gap: "1.5rem",
          }}
        >
          {/* Filter & Selection Controls */}
          <div style={{ display: "flex", flexDirection: "column", gap: "0.8rem" }}>
            <label style={{ fontSize: "0.78rem", textTransform: "uppercase", letterSpacing: "0.08em", color: "var(--text-muted)", fontWeight: 600 }}>
              Filter & Select Cohort
            </label>

            {/* Degree Filter */}
            <div style={{ display: "flex", flexDirection: "column", gap: "0.25rem" }}>
              <span style={{ fontSize: "0.72rem", color: "var(--text-muted)" }}>Degree</span>
              <select
                value={filterDegree}
                onChange={(e) => {
                  setFilterDegree(e.target.value);
                  setSelectedSection(""); // reset selection when filters change
                }}
                style={{
                  fontFamily: "inherit",
                  background: "var(--bg-color)",
                  color: "var(--text-main)",
                  border: "1px solid var(--border-color)",
                  borderRadius: "var(--radius-md)",
                  padding: "0.45rem 0.6rem",
                  fontSize: "0.8rem",
                  width: "100%",
                  cursor: "pointer",
                  outline: "none",
                }}
              >
                <option value="all">All Degrees</option>
                <option value="btech">B.Tech</option>
                <option value="mtech">M.Tech</option>
              </select>
            </div>

            {/* Year Filter */}
            <div style={{ display: "flex", flexDirection: "column", gap: "0.25rem" }}>
              <span style={{ fontSize: "0.72rem", color: "var(--text-muted)" }}>Year</span>
              <select
                value={filterYear}
                onChange={(e) => {
                  setFilterYear(e.target.value);
                  setSelectedSection(""); // reset selection when filters change
                }}
                style={{
                  fontFamily: "inherit",
                  background: "var(--bg-color)",
                  color: "var(--text-main)",
                  border: "1px solid var(--border-color)",
                  borderRadius: "var(--radius-md)",
                  padding: "0.45rem 0.6rem",
                  fontSize: "0.8rem",
                  width: "100%",
                  cursor: "pointer",
                  outline: "none",
                }}
              >
                <option value="all">All Years</option>
                <option value="Y1">Year 1 (Y1)</option>
                <option value="Y2">Year 2 (Y2)</option>
                <option value="Y3">Year 3 (Y3)</option>
                <option value="Y4">Year 4 (Y4)</option>
              </select>
            </div>

            {/* Section Selection */}
            <div style={{ display: "flex", flexDirection: "column", gap: "0.25rem", marginTop: "0.2rem" }}>
              <span style={{ fontSize: "0.72rem", color: "var(--text-muted)", fontWeight: 600 }}>Section Class</span>
              <select
                value={selectedSection}
                onChange={(e) => setSelectedSection(e.target.value)}
                style={{
                  fontFamily: "inherit",
                  background: "var(--bg-color)",
                  color: "var(--text-main)",
                  border: "1px solid var(--border-color)",
                  borderRadius: "var(--radius-md)",
                  padding: "0.6rem",
                  fontSize: "0.85rem",
                  width: "100%",
                  cursor: "pointer",
                  outline: "none",
                  borderColor: selectedSection ? "var(--primary)" : "var(--border-color)",
                }}
              >
                <option value="">-- Choose a Section ({filteredSections.length} available) --</option>
                {filteredSections.map((secId) => (
                  <option key={secId} value={secId}>
                    {db?.sections[secId]?.label || secId}
                  </option>
                ))}
              </select>
            </div>
          </div>

          {/* ── Other-Dept Faculty Limit Panel ──────────────────────── */}
          {academicProfile && (
            <div
              className="card animate-fade-in"
              style={{
                padding: "1.1rem",
                background: "linear-gradient(135deg, rgba(79, 70, 229, 0.08), rgba(59, 130, 246, 0.06))",
                border: "1px solid rgba(99, 102, 241, 0.25)",
                display: "flex",
                flexDirection: "column",
                gap: "0.75rem",
              }}
            >
              <h4
                style={{
                  fontSize: "0.85rem",
                  fontWeight: 700,
                  color: "var(--text-heading)",
                  borderBottom: "1px solid var(--border-color)",
                  paddingBottom: "0.4rem",
                  margin: 0,
                  display: "flex",
                  alignItems: "center",
                  gap: "0.4rem",
                }}
              >
                <span>🏫</span> Other Dept. Faculty Limits
              </h4>

              {/* Subject steppers container */}
              <div
                style={{
                  display: "flex",
                  flexDirection: "column",
                  gap: "0.6rem",
                  maxHeight: "300px",
                  overflowY: "auto",
                  paddingRight: "0.25rem",
                }}
              >
                {otherDeptSubjects.map((sub) => {
                  const currentVal = subjectLimits[sub.courseCode] ?? sub.currentLimit;
                  const maxCount = sub.totalSections;
                  return (
                    <div
                      key={sub.courseCode}
                      style={{
                        display: "flex",
                        flexDirection: "column",
                        gap: "0.4rem",
                        background: "rgba(0, 0, 0, 0.15)",
                        padding: "0.6rem 0.8rem",
                        borderRadius: "var(--radius-md)",
                        border: "1px solid rgba(255, 255, 255, 0.02)",
                      }}
                    >
                      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start" }}>
                        <div style={{ display: "flex", flexDirection: "column", gap: "0.15rem", maxWidth: "70%" }}>
                          <span style={{ fontSize: "0.72rem", fontWeight: 700, color: "var(--accent2, #58a6ff)" }}>
                            {sub.courseCode} ({sub.department})
                          </span>
                          <span style={{ fontSize: "0.75rem", color: "var(--text-main)", fontWeight: 500, lineHeight: "1.2" }}>
                            {sub.courseName}
                          </span>
                          <span style={{ fontSize: "0.65rem", color: "var(--text-muted)", marginTop: "0.1rem" }}>
                            Total Classes/Sections: {sub.totalSections}
                          </span>
                        </div>

                        <div style={{ display: "flex", alignItems: "center", gap: "0.4rem", alignSelf: "center" }}>
                          <button
                            onClick={() => {
                              setSubjectLimits((prev) => ({
                                ...prev,
                                [sub.courseCode]: Math.max(1, currentVal - 1),
                              }));
                            }}
                            disabled={currentVal <= 1 || isResolving}
                            style={{
                              width: "22px",
                              height: "22px",
                              borderRadius: "4px",
                              border: "1px solid var(--border-color)",
                              background: "var(--bg-color)",
                              color: "var(--text-heading)",
                              fontSize: "0.85rem",
                              fontWeight: 700,
                              cursor: currentVal <= 1 || isResolving ? "not-allowed" : "pointer",
                              opacity: currentVal <= 1 || isResolving ? 0.35 : 1,
                              display: "flex",
                              alignItems: "center",
                              justifyContent: "center",
                            }}
                          >
                            −
                          </button>

                          <span style={{ fontSize: "0.82rem", fontWeight: 700, minWidth: "20px", textAlign: "center", color: "var(--primary)" }}>
                            {currentVal}
                          </span>

                          <button
                            onClick={() => {
                              setSubjectLimits((prev) => ({
                                ...prev,
                                [sub.courseCode]: Math.min(maxCount, currentVal + 1),
                              }));
                            }}
                            disabled={currentVal >= maxCount || isResolving}
                            style={{
                              width: "22px",
                              height: "22px",
                              borderRadius: "4px",
                              border: "1px solid var(--border-color)",
                              background: "var(--bg-color)",
                              color: "var(--text-heading)",
                              fontSize: "0.85rem",
                              fontWeight: 700,
                              cursor: currentVal >= maxCount || isResolving ? "not-allowed" : "pointer",
                              opacity: currentVal >= maxCount || isResolving ? 0.35 : 1,
                              display: "flex",
                              alignItems: "center",
                              justifyContent: "center",
                            }}
                          >
                            +
                          </button>
                        </div>
                      </div>
                    </div>
                  );
                })}
              </div>

              {/* Apply button */}
              <button
                onClick={handleApplyFacultyLimit}
                disabled={
                  isResolving ||
                  otherDeptSubjects.length === 0 ||
                  Object.entries(subjectLimits).every(([courseCode, val]) => {
                    const originalSub = otherDeptSubjects.find((s) => s.courseCode === courseCode);
                    return val === originalSub?.currentLimit;
                  })
                }
                className="btn btn-primary"
                style={{
                  fontSize: "0.78rem",
                  padding: "0.5rem 0.75rem",
                  width: "100%",
                  opacity: isResolving ? 0.5 : 1,
                  cursor: isResolving ? "not-allowed" : "pointer",
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "center",
                  gap: "0.4rem",
                  marginTop: "0.25rem",
                }}
              >
                {isResolving ? (
                  <>
                    <span style={{ animation: "spin 1s linear infinite", display: "inline-block" }}>⏳</span>
                    Re-solving...
                  </>
                ) : (
                  <>
                    🔄 Apply Limits & Re-solve
                  </>
                )}
              </button>
            </div>
          )}

          {/* Section Curriculum / Subjects */}
          {selectedSection && sectionSubjects.length > 0 && (
            <div className="card animate-fade-in" style={{ padding: "1.1rem", background: "rgba(0, 0, 0, 0.15)", border: "1px solid var(--border-color)", display: "flex", flexDirection: "column", gap: "0.75rem" }}>
              <h4 style={{ fontSize: "0.85rem", fontWeight: 700, color: "var(--text-heading)", borderBottom: "1px solid var(--border-color)", paddingBottom: "0.4rem", margin: 0 }}>
                📚 Course Curriculum
              </h4>
              <div style={{ display: "flex", flexDirection: "column", gap: "0.55rem", maxHeight: "250px", overflowY: "auto", paddingRight: "0.25rem" }}>
                {sectionSubjects.map((sub) => (
                  <div key={sub.code} style={{ display: "flex", flexDirection: "column", gap: "0.1rem", borderBottom: "1px solid rgba(255, 255, 255, 0.05)", paddingBottom: "0.45rem" }}>
                    <span style={{ fontSize: "0.72rem", fontWeight: 700, color: "var(--accent2, #58a6ff)" }}>{sub.code}</span>
                    <span style={{ fontSize: "0.78rem", color: "var(--text-main)", lineHeight: "1.2" }}>{sub.name}</span>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Section Stats Panel */}
          {selectedSection && (
            <div className="card animate-fade-in" style={{ padding: "1.1rem", background: "rgba(0, 0, 0, 0.15)", border: "1px solid var(--border-color)", display: "flex", flexDirection: "column", gap: "0.75rem" }}>
              <h4 style={{ fontSize: "0.85rem", fontWeight: 700, color: "var(--text-heading)", borderBottom: "1px solid var(--border-color)", paddingBottom: "0.4rem", margin: 0 }}>
                Section Statistics
              </h4>
              <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.78rem" }}>
                <span style={{ color: "var(--text-muted)" }}>Home Room</span>
                <span style={{ fontWeight: 600, color: "var(--primary)" }}>{db?.sections[selectedSection]?.home_room}</span>
              </div>
              <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.78rem" }}>
                <span style={{ color: "var(--text-muted)" }}>Active Hours</span>
                <span style={{ fontWeight: 600, color: "var(--text-heading)" }}>{db?.sections[selectedSection]?.dto.total_active_periods} hours/wk</span>
              </div>
              <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.78rem" }}>
                <span style={{ color: "var(--text-muted)" }}>Reschedule Status</span>
                <span style={{ fontWeight: 600, color: hasChanges ? "var(--warning)" : "var(--success)" }}>
                  {hasChanges ? `${pendingMoves.length} pending` : "Clean"}
                </span>
              </div>
              {totalConflicts > 0 && (
                <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.78rem", color: "var(--danger)", borderTop: "1px dashed rgba(248,81,73,0.3)", paddingTop: "0.4rem" }}>
                  <span style={{ fontWeight: 600 }}>Active Conflicts</span>
                  <span style={{ fontWeight: 700 }}>{sectionConflicts} in sec / {totalConflicts} total</span>
                </div>
              )}
              {emptyP1Days.length > 0 && (
                <div
                  style={{
                    marginTop: "0.2rem",
                    padding: "0.5rem 0.75rem",
                    background: "rgba(248, 81, 73, 0.08)",
                    border: "1px solid rgba(248, 81, 73, 0.3)",
                    borderRadius: "var(--radius-md)",
                    fontSize: "0.72rem",
                    color: "var(--danger)",
                    display: "flex",
                    flexDirection: "column",
                    gap: "0.2rem",
                  }}
                >
                  <span style={{ fontWeight: 700 }}>⚠️ First Hour (P1) is Empty:</span>
                  <span style={{ fontWeight: 600, color: "var(--text-heading)" }}>{emptyP1Days.join(", ")}</span>
                  <span style={{ fontSize: "0.62rem", color: "var(--text-muted)", marginTop: "0.1rem" }}>
                    First hour of class must be filled for everyone.
                  </span>
                </div>
              )}
            </div>
          )}

          {/* Pending Changes Log */}
          {pendingMoves.length > 0 && (
            <div className="card animate-scale-in" style={{ padding: "1.1rem", border: "1px dashed var(--warning)", background: "rgba(210,153,34,0.05)", display: "flex", flexDirection: "column", gap: "0.5rem" }}>
              <div style={{ fontSize: "0.78rem", fontWeight: 700, color: "var(--warning)", display: "flex", alignItems: "center", gap: "0.3rem" }}>
                <span>⚠️</span> Reschedule Pending Moves
              </div>
              <ul style={{ margin: 0, paddingLeft: "1.1rem", fontSize: "0.7rem", color: "var(--text-muted)", display: "flex", flexDirection: "column", gap: "0.3rem", maxHeight: "180px", overflowY: "auto" }}>
                {pendingMoves.map((m, i) => (
                  <li key={i}>{m.text}</li>
                ))}
              </ul>
            </div>
          )}
        </aside>

        {/* Timetable grid workspace */}
        <div style={{ flex: 1, overflowX: "auto", padding: "1.5rem 2rem", background: "var(--bg-color)", height: "100%" }}>
          {selectedSection ? (
            <div className="card animate-fade-in" style={{ padding: "1.5rem", minWidth: "900px", background: "var(--card-bg)" }}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "1.25rem", borderBottom: "1px solid var(--border-color)", paddingBottom: "0.75rem" }}>
                <h3 style={{ fontWeight: 800, color: "var(--text-heading)", fontSize: "1.15rem", margin: 0 }}>
                  {db?.sections[selectedSection]?.label} — Interactive Schedule
                </h3>

                {/* Legend */}
                <div style={{ display: "flex", gap: "0.85rem", fontSize: "0.7rem" }}>
                  {[
                    { color: "linear-gradient(135deg, #4f46e5, #3b82f6)", label: "Theory" },
                    { color: "linear-gradient(135deg, #1e293b, #0f172a)", label: "Lab", border: "1px solid var(--primary)" },
                    { color: "linear-gradient(135deg, #7c3aed, #4f46e5)", label: "Joint" },
                    { color: "linear-gradient(135deg, #15803d, #166534)", label: "Namesake/Yoga" },
                  ].map((leg) => (
                    <div key={leg.label} style={{ display: "flex", alignItems: "center", gap: "0.3rem" }}>
                      <div style={{ width: 12, height: 12, borderRadius: 3, background: leg.color, border: leg.border }} />
                      <span style={{ color: "var(--text-muted)", fontWeight: 500 }}>{leg.label}</span>
                    </div>
                  ))}
                </div>
              </div>

              {/* Responsive 5x8 Timetable grid */}
              <table style={{ width: "100%", borderCollapse: "collapse", tableLayout: "fixed" }}>
                <thead>
                  <tr>
                    {[
                      <th
                        key="day-header"
                        style={{ width: "70px", padding: "0.5rem", background: "rgba(22, 27, 34, 0.9)", border: "1px solid var(--border-color)", color: "var(--text-heading)", fontWeight: 600, fontSize: "0.72rem" }}
                      >
                        Day
                      </th>,
                      ...["8:00-8:50 P1", "8:50-9:40 P2", "BREAK", "10:00-10:50 P3", "10:50-11:40 P4", "LUNCH", "12:30-1:15 P5", "1:15-2:00 P6", "2:00-2:45 P7"].map((hdr, hIdx) => (
                        <th
                          key={hdr}
                          style={{
                            padding: "0.5rem",
                            background: "rgba(22, 27, 34, 0.9)",
                            border: "1px solid var(--border-color)",
                            color: "var(--text-heading)",
                            fontWeight: 500,
                            fontSize: "0.7rem",
                            width: hIdx === 2 ? "36px" : hIdx === 5 ? "42px" : "auto",
                          }}
                        >
                          {hdr.includes(" ") ? (
                            <>
                              {hdr.split(" ")[0]}
                              <br />
                              <span style={{ fontSize: "0.6rem", color: "var(--text-muted)", fontWeight: 600 }}>{hdr.split(" ")[1]}</span>
                            </>
                          ) : (
                            hdr
                          )}
                        </th>
                      ))
                    ]}
                  </tr>
                </thead>
                <tbody>
                  {DAYS.map((dayName, dIdx) => {
                    const rowCells = [];

                    // Day Label
                    rowCells.push(
                      <td
                        key={`day-label-${dayName}`}
                        style={{ background: "rgba(22, 27, 34, 0.6)", border: "1px solid var(--border-color)", textAlign: "center", fontWeight: 700, fontSize: "0.75rem", color: "var(--text-heading)", textTransform: "uppercase" }}
                      >
                        {dayName.substring(0, 3)}
                      </td>
                    );

                    for (let pIdx = 0; pIdx < 8; pIdx++) {
                      const slotId = dIdx * 8 + pIdx;

                      // Render break Column with rowspan=5 on Monday row
                      const breakCell = pIdx === 2 && dIdx === 0 && (
                        <td
                          key="break-col"
                          rowSpan={5}
                          style={{
                            width: "36px",
                            border: "1px solid var(--border-color)",
                            background: "rgba(22, 27, 34, 0.8)",
                            color: "var(--text-muted)",
                            fontSize: "0.6rem",
                            fontWeight: 700,
                            letterSpacing: "2px",
                            writingMode: "vertical-lr",
                            transform: "rotate(180deg)",
                            textAlign: "center",
                            verticalAlign: "middle",
                          }}
                        >
                          BREAK
                        </td>
                      );

                      // Render lunch Column with rowspan=5 on Monday row
                      const lunchCell = pIdx === 4 && dIdx === 0 && (
                        <td
                          key="lunch-col"
                          rowSpan={5}
                          style={{
                            width: "42px",
                            border: "1px solid var(--border-color)",
                            background: "rgba(22, 27, 34, 0.8)",
                            color: "var(--text-muted)",
                            fontSize: "0.62rem",
                            fontWeight: 700,
                            letterSpacing: "3px",
                            writingMode: "vertical-lr",
                            transform: "rotate(180deg)",
                            textAlign: "center",
                            verticalAlign: "middle",
                          }}
                        >
                          LUNCH BREAK
                        </td>
                      );

                      if (pIdx === 4) {
                        if (dIdx === 0) {
                          rowCells.push(lunchCell);
                        }
                        continue;
                      }

                      if (pIdx === 2 && dIdx === 0) {
                        rowCells.push(breakCell);
                      }

                      const cellEvents = getSectionEventsAtSlot(selectedSection, slotId);

                      // Highlight cells during dragover
                      const isDragOver = dragOverSlot === slotId;
                      const dragClass = isDragOver ? (dragIsValid ? "rgba(63, 185, 80, 0.15)" : "rgba(248, 81, 73, 0.15)") : "transparent";
                      const dragOutline = isDragOver ? `2px dashed ${dragIsValid ? "var(--success)" : "var(--danger)"}` : "none";

                      rowCells.push(
                        <td
                          key={`cell-${slotId}`}
                          onDragOver={(e) => handleDragOver(e, slotId)}
                          onDragLeave={handleDragLeave}
                          onDrop={(e) => handleDrop(e, slotId)}
                          style={{
                            height: "94px",
                            border: "1px solid var(--border-color)",
                            background: dragClass,
                            outline: dragOutline,
                            outlineOffset: "-3px",
                            padding: "0.3rem",
                            verticalAlign: "top",
                            transition: "all 0.15s ease",
                          }}
                        >
                          {cellEvents.length > 0 ? (
                            <div style={{ display: "flex", flexDirection: "column", gap: "0.25rem", height: "100%" }}>
                              {cellEvents.map((instId) => {
                                const inst = instances[instId];
                                const assign = currentAssignments[instId];
                                if (!inst || !assign) return null;

                                const conflicts = checkConflictsForCard(instId, assign.start_slot);
                                const hasConflict = conflicts.length > 0;
                                const colorClass = getColorClass(inst);

                                // Determine background gradients
                                let bgGradient = "linear-gradient(135deg, #4f46e5, #3b82f6)"; // default theory
                                let borderLeft = "none";
                                if (colorClass === "color-namesake") bgGradient = "linear-gradient(135deg, #15803d, #166534)";
                                else if (colorClass === "color-joint") bgGradient = "linear-gradient(135deg, #7c3aed, #4f46e5)";
                                else if (colorClass === "color-lab") {
                                  bgGradient = "linear-gradient(135deg, #1e293b, #0f172a)";
                                  borderLeft = "3px solid var(--primary)";
                                }

                                return (
                                  <div
                                    key={instId}
                                    draggable
                                    onDragStart={(e) => handleDragStart(e, instId)}
                                    onDragEnd={handleDragEnd}
                                    title={hasConflict ? `Schedule Conflict:\n${conflicts.join("\n")}` : `${inst.course_name}`}
                                    style={{
                                      background: hasConflict ? "rgba(248,81,73,0.18)" : bgGradient,
                                      border: hasConflict ? "2px solid var(--danger)" : "1px solid rgba(255,255,255,0.06)",
                                      borderLeft: hasConflict ? "3px solid var(--danger)" : borderLeft,
                                      borderRadius: "5px",
                                      padding: "0.4rem 0.5rem",
                                      fontSize: "0.68rem",
                                      cursor: "grab",
                                      display: "flex",
                                      flexDirection: "column",
                                      justifyContent: "space-between",
                                      height: cellEvents.length > 1 ? "40px" : "100%",
                                      boxShadow: "0 2px 6px rgba(0, 0, 0, 0.2)",
                                      transition: "transform 0.15s ease",
                                      position: "relative",
                                    }}
                                    className="class-card-wrapper"
                                  >
                                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", fontWeight: 700, fontSize: "0.62rem", textShadow: "0 1px 2px rgba(0,0,0,0.5)" }}>
                                      <span>{inst.course_code}</span>
                                      {hasConflict && (
                                        <span style={{ background: "var(--danger)", color: "white", fontSize: "0.55rem", padding: "1px 3px", borderRadius: "3px", fontWeight: 800 }}>
                                          CONFLICT
                                        </span>
                                      )}
                                    </div>
                                    {cellEvents.length === 1 && (
                                      <div style={{ fontWeight: 500, lineHeight: 1.25, margin: "0.2rem 0", overflow: "hidden", textOverflow: "ellipsis", display: "-webkit-box", WebkitLineClamp: 2, WebkitBoxOrient: "vertical", fontSize: "0.65rem", color: "rgba(255,255,255,0.9)" }}>
                                        {inst.course_name}
                                      </div>
                                    )}
                                    <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.6rem", borderTop: "1px solid rgba(255, 255, 255, 0.1)", paddingTop: "0.2rem", marginTop: "auto", color: "rgba(255,255,255,0.75)" }}>
                                      <span style={{ maxWidth: "70%", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                                        {inst.instructors.map(i => i.startsWith("TBD_") ? i.split("_")[1] || "TBD" : i).join(", ")}
                                      </span>
                                      <span style={{ background: "rgba(0,0,0,0.25)", padding: "1px 3px", borderRadius: "2px", fontWeight: 600 }}>
                                        {assign.room_id.replace("_Y4", "")}
                                      </span>
                                    </div>
                                  </div>
                                );
                              })}
                            </div>
                          ) : (
                            <div style={{ color: "rgba(255,255,255,0.06)", fontSize: "0.68rem", display: "flex", alignItems: "center", justifyContent: "center", height: "100%", userSelect: "none", border: "1px dashed rgba(255,255,255,0.04)", borderRadius: "4px" }}>
                              FREE
                            </div>
                          )}
                        </td>
                      );
                    }

                    return (
                      <tr key={dayName}>
                        {rowCells}
                      </tr>
                    );
                  })}
                </tbody>
              </table>

              <div style={{ marginTop: "1.25rem", fontSize: "0.75rem", color: "var(--text-muted)", display: "flex", alignItems: "center", gap: "0.4rem" }}>
                <span>💡</span> <strong>Rescheduling Guide:</strong> Drag classes to reschedule them · Joint/Parallel electives sync automatically across cohorts · Global backtracking cascades auto-resolve blocker conflicts!
              </div>
            </div>
          ) : (
            <div style={{ display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", height: "100%", minHeight: "450px", color: "var(--text-muted)" }}>
              <div style={{ fontSize: "3rem", marginBottom: "1rem" }}>📁</div>
              <h3 style={{ fontSize: "1.1rem", fontWeight: 700, color: "var(--text-heading)", marginBottom: "0.3rem" }}>
                No Section Selected
              </h3>
              <p style={{ fontSize: "0.8rem", color: "var(--text-muted)" }}>
                Please choose a cohort section from the sidebar selector on the left to start interactive editing.
              </p>
            </div>
          )}
        </div>
      </div>
    </main>
  );
}
