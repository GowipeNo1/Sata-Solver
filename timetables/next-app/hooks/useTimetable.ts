"use client";
import { useMemo } from "react";
import { useTimetableStore } from "@/store/useTimetableStore";

export function useTimetableGrid() {
  const selectedSectionId = useTimetableStore((s) => s.ui.selectedSectionId);
  const subjects = useTimetableStore((s) => s.subjects);
  const faculties = useTimetableStore((s) => s.faculties);
  const rooms = useTimetableStore((s) => s.rooms);

  return useMemo(
    () => ({ selectedSectionId, subjects, faculties, rooms }),
    [selectedSectionId, subjects, faculties, rooms]
  );
}

export function useTimetableStats() {
  const rooms = useTimetableStore((s) => s.rooms);
  const faculties = useTimetableStore((s) => s.faculties);

  return useMemo(
    () => ({
      totalRooms: Object.keys(rooms).length,
      totalFaculty: Object.keys(faculties).length,
    }),
    [rooms, faculties]
  );
}
