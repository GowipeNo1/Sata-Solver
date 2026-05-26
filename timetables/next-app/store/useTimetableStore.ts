import { create } from "zustand";
import { immer } from "zustand/middleware/immer";
import type { Room, Faculty, Subject } from "@/types/timetable";

// ── Minimal local types for UI state only ────────────────────────────────────
interface UIState {
  selectedSectionId: string | null;
  sidebarOpen: boolean;
  activeView: "week" | "day" | "list";
}

interface StoreState {
  ui: UIState;
  // cached data loaded client-side if needed
  rooms: Record<string, Room>;
  faculties: Record<string, Faculty>;
  subjects: Record<string, Subject>;
}

interface Actions {
  selectSection: (id: string | null) => void;
  setSidebarOpen: (open: boolean) => void;
  setActiveView: (view: "week" | "day" | "list") => void;
}

const initialState: StoreState = {
  ui: {
    selectedSectionId: null,
    sidebarOpen: true,
    activeView: "week",
  },
  rooms: {},
  faculties: {},
  subjects: {},
};

export const useTimetableStore = create<StoreState & Actions>()(
  immer((set) => ({
    ...initialState,

    selectSection: (id) =>
      set((state) => { state.ui.selectedSectionId = id; }),

    setSidebarOpen: (open) =>
      set((state) => { state.ui.sidebarOpen = open; }),

    setActiveView: (view) =>
      set((state) => { state.ui.activeView = view; }),
  }))
);

