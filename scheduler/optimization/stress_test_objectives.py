import sys
import os
import json
import time
from typing import List, Tuple, Dict, Any
from ortools.sat.python import cp_model

# Ensure parent directory is in python path to import scheduler
sys.path.insert(0, os.path.abspath("f:/Desktop/Sata Solver"))

from scheduler.domain_models.enums import SubjectType, SubjectPriority, RoomType
from scheduler.domain_models.models import (
    Subject, Faculty, Room, Section, TimeSlot, AcademicCalendar, TimeWindow
)
from scheduler.variable_generation.manager import VariableGenerationManager
from scheduler.constraints.faculty_constraints import (
    apply_faculty_no_overlap, apply_faculty_availability, apply_faculty_daily_load
)
from scheduler.constraints.room_constraints import apply_room_capacity_and_overlap

# Objectives
from scheduler.objectives.compactness import build_compactness_objective
from scheduler.objectives.energy_matrix import build_energy_objective
from scheduler.objectives.faculty_comfort import build_faculty_comfort_objective
from scheduler.objectives.weekly_balance import build_weekly_balance_objective

from scheduler.optimization.solver_engine import LexicographicSolver

def generate_optimization_universe() -> Tuple[
    List[Subject], List[Faculty], List[Room], List[Section], AcademicCalendar
]:
    """Generates a highly-flexible scheduling universe to allow for objective behavioral shifts."""
    
    # 3 Days, 6 periods per day = 18 slots
    # Standard morning slots (P0, P1, P2) have high positive energy scores (100, 80, 60).
    # Late afternoon slots (P4, P5) have negative utility scores (-50, -100).
    slots = []
    slot_id = 0
    for day in range(3):
        for period in range(6):
            if period == 0:
                score = 100.0
            elif period == 1:
                score = 80.0
            elif period == 2:
                score = 60.0
            elif period == 3:
                score = 0.0
            elif period == 4:
                score = -50.0
            else:
                score = -100.0
                
            slots.append(TimeSlot(id=slot_id, day=day, period=period, energy_score=score))
            slot_id += 1
            
    calendar = AcademicCalendar(
        id="CAL-OPT",
        name="Optimization Calendar",
        days_per_week=3,
        periods_per_day=6,
        time_slots=slots
    )

    # Core high-weight math theory, physics theory, CS lab, and low-weight VAC Ethics
    math_theory = Subject(
        id="MA201T", code="MA201T", name="Discrete Math",
        type=SubjectType.THEORY, weekly_hours=3, contiguous_required=1,
        energy_weight=1.8, requires_lab=False, allowed_room_ids=None, faculty_ids=["FAC-SMITH"]
    )
    
    physics_theory = Subject(
        id="PH201T", code="PH201T", name="Quantum Physics",
        type=SubjectType.THEORY, weekly_hours=3, contiguous_required=1,
        energy_weight=1.5, requires_lab=False, allowed_room_ids=None, faculty_ids=["FAC-JONES"]
    )
    
    python_lab = Subject(
        id="CS201L", code="CS201L", name="Python Programming Lab",
        type=SubjectType.LAB, weekly_hours=4, contiguous_required=2,
        energy_weight=1.2, requires_lab=True, allowed_room_ids=None, faculty_ids=["FAC-ALICE"]
    )
    
    val_added = Subject(
        id="VA201V", code="VA201V", name="Ethics Seminar",
        type=SubjectType.VALUE_ADDED, weekly_hours=2, contiguous_required=1,
        energy_weight=0.4, requires_lab=False, allowed_room_ids=None, faculty_ids=["FAC-ALICE"]
    )
    
    subjects = [math_theory, physics_theory, python_lab, val_added]

    # Faculty with custom preferred windows
    # Alice prefers Day 1 periods 0-2 (Morning)
    # Smith prefers Day 0 periods 0-2 (Morning)
    # Jones prefers Day 2 periods 0-2 (Morning)
    alice_pref = [TimeWindow(day=1, start_period=0, end_period=2)]
    smith_pref = [TimeWindow(day=0, start_period=0, end_period=2)]
    jones_pref = [TimeWindow(day=2, start_period=0, end_period=2)]

    prof_alice = Faculty(
        id="FAC-ALICE", name="Prof. Alice", department="CS",
        max_daily_load=4, max_weekly_load=12, unavailable_windows=[], preferred_windows=alice_pref
    )
    
    dr_smith = Faculty(
        id="FAC-SMITH", name="Dr. Smith", department="Math",
        max_daily_load=4, max_weekly_load=8, unavailable_windows=[], preferred_windows=smith_pref
    )
    
    dr_jones = Faculty(
        id="FAC-JONES", name="Dr. Jones", department="Physics",
        max_daily_load=4, max_weekly_load=8, unavailable_windows=[], preferred_windows=jones_pref
    )
    
    faculties = [prof_alice, dr_smith, dr_jones]

    # Rooms
    lab_room = Room(id="ROOM-LAB", name="CS Lab", type=RoomType.LABORATORY, capacity=50, building="Tech")
    lec_room = Room(id="ROOM-LEC", name="Lecture Hall 1", type=RoomType.LECTURE_HALL, capacity=50, building="Main")
    rooms = [lab_room, lec_room]

    # Sections
    sec_a = Section(id="SEC-A", name="Sec A CS", student_count=30, core_subject_ids=["MA201T", "CS201L", "VA201V"])
    sec_b = Section(id="SEC-B", name="Sec B Physics", student_count=30, core_subject_ids=["PH201T", "CS201L", "VA201V"])
    sections = [sec_a, sec_b]

    return subjects, faculties, rooms, sections, calendar

def run_objective_activation_stage(enabled_layers: List[str]) -> Dict[str, Any]:
    """Runs the optimization kernel with only a subset of objectives enabled."""
    subjects, faculties, rooms, sections, calendar = generate_optimization_universe()
    subjects_dict = {s.id: s for s in subjects}

    model = cp_model.CpModel()
    manager = VariableGenerationManager(
        model=model, calendar=calendar, sections=sections, subjects=subjects, faculties=faculties, rooms=rooms
    )
    registry = manager.generate_all_variables()

    intervals = registry["intervals"]
    occupancy = registry["occupancy"]
    rooms_vars = registry["rooms"]
    faculty_active = registry["faculty_active"]
    section_active = registry["section_active"]

    # 1. Apply Faculty overlaps
    for fac in faculties:
        fac_intervals = []
        for sec in sections:
            for sub_id in sec.core_subject_ids:
                sub = subjects_dict[sub_id]
                if fac.id in sub.faculty_ids:
                    blocks = intervals[sec.id][sub_id]
                    for block in blocks:
                        fac_intervals.append(block["interval"])
        if fac_intervals:
            model.AddNoOverlap(fac_intervals)

    # 2. Faculty availability
    apply_faculty_availability(model, occupancy, faculties, sections, calendar.time_slots, subjects_dict)

    # 3. Faculty daily load limit
    apply_faculty_daily_load(model, occupancy, faculties, sections, calendar.time_slots, calendar.periods_per_day, subjects_dict)

    # 4. Room collisions
    apply_room_capacity_and_overlap(model, rooms_vars, intervals, rooms, sections, calendar.time_slots, subjects_dict)

    # 5. Build Stage Objectives and define Lexicographic Phases
    phases = []

    # Layer 1: Compactness (Idle gap minimization)
    if "COMPACTNESS" in enabled_layers:
        compact_expr, _ = build_compactness_objective(model, occupancy, sections, calendar.time_slots, calendar.periods_per_day)
        phases.append({
            "name": "COMPACTNESS",
            "objective": compact_expr,
            "direction": "minimize",
            "tolerance": 0.05  # Lock within 5% tolerance
        })

    # Layer 2: Energy Utility Matrix (Maximize academic quality)
    if "ENERGY_MATRIX" in enabled_layers:
        energy_expr = build_energy_objective(model, occupancy, sections, calendar.time_slots, subjects_dict)
        phases.append({
            "name": "ENERGY_MATRIX",
            "objective": energy_expr,
            "direction": "maximize",
            "tolerance": 0.05
        })

    # Layer 3: Faculty Comfort (Strain consecutive penalties + Preferences rewards)
    if "FACULTY_COMFORT" in enabled_layers:
        comfort_expr, _ = build_faculty_comfort_objective(model, faculty_active, faculties, calendar.time_slots, calendar.periods_per_day)
        phases.append({
            "name": "FACULTY_COMFORT",
            "objective": comfort_expr,
            "direction": "minimize",
            "tolerance": 0.05
        })

    # Layer 4: Weekly Balance (Minimize peak loads)
    if "WEEKLY_BALANCE" in enabled_layers:
        balance_expr, _ = build_weekly_balance_objective(model, faculty_active, section_active, faculties, sections, calendar.time_slots, calendar.periods_per_day)
        phases.append({
            "name": "WEEKLY_BALANCE",
            "objective": balance_expr,
            "direction": "minimize",
            "tolerance": 0.05
        })

    # Execute Solver Engine
    solver_engine = LexicographicSolver(model)
    
    start_solve_time = time.perf_counter()
    status, telemetry = solver_engine.optimize(phases)
    total_solve_time = time.perf_counter() - start_solve_time

    # 6. Post-Solve Telemetry Collector (Collect raw metric scores for interaction analysis)
    metrics = {
        "status": cp_model.CpSolver().StatusName(status),
        "total_solve_time": total_solve_time,
        "phases_run": len(phases),
        "metrics": {}
    }

    if status in [cp_model.OPTIMAL, cp_model.FEASIBLE]:
        # A. Calculate actual student idle gaps
        total_gaps = 0
        days = range(3)
        for sec in sections:
            for day in days:
                active_p = []
                for p in range(6):
                    t = day * 6 + p
                    is_active = 0
                    for sub_id in sec.core_subject_ids:
                        occ_key = (sec.id, sub_id, t)
                        if occ_key in occupancy:
                            if solver_engine.solver.Value(occupancy[occ_key]) == 1:
                                is_active = 1
                                break
                    active_p.append(is_active)
                
                # Check for idle gaps (0 sandwiched between 1s)
                if sum(active_p) > 1:
                    first = active_p.index(1)
                    last = len(active_p) - 1 - active_p[::-1].index(1)
                    for idx in range(first, last):
                        if active_p[idx] == 0:
                            total_gaps += 1

        # B. Calculate actual energy utility score
        total_energy = 0
        for sec in sections:
            for sub_id in sec.core_subject_ids:
                sub = subjects_dict[sub_id]
                for ts in calendar.time_slots:
                    occ_key = (sec.id, sub_id, ts.id)
                    if occ_key in occupancy:
                        if solver_engine.solver.Value(occupancy[occ_key]) == 1:
                            total_energy += int(sub.energy_weight * ts.energy_score)

        # C. Calculate actual consecutive teaching strain occurrences (3 contiguous periods)
        total_consec_strain = 0
        for fac in faculties:
            for day in days:
                for p in range(4):
                    t1 = day * 6 + p
                    t2 = t1 + 1
                    t3 = t1 + 2
                    
                    key1 = (fac.id, t1)
                    key2 = (fac.id, t2)
                    key3 = (fac.id, t3)
                    
                    if key1 in faculty_active and key2 in faculty_active and key3 in faculty_active:
                        v1 = solver_engine.solver.Value(faculty_active[key1])
                        v2 = solver_engine.solver.Value(faculty_active[key2])
                        v3 = solver_engine.solver.Value(faculty_active[key3])
                        if v1 == 1 and v2 == 1 and v3 == 1:
                            total_consec_strain += 1

        # D. Calculate actual faculty preferred window matches
        total_pref_matches = 0
        for fac in faculties:
            for window in fac.preferred_windows:
                for ts in calendar.time_slots:
                    if ts.day == window.day and window.start_period <= ts.period <= window.end_period:
                        key = (fac.id, ts.id)
                        if key in faculty_active:
                            if solver_engine.solver.Value(faculty_active[key]) == 1:
                                total_pref_matches += 1

        # E. Calculate maximum daily load peak (weekly balance metrics)
        fac_loads = []
        for fac in faculties:
            fac_daily_loads = []
            for day in days:
                load = 0
                for p in range(6):
                    t = day * 6 + p
                    key = (fac.id, t)
                    if key in faculty_active:
                        if solver_engine.solver.Value(faculty_active[key]) == 1:
                            load += 1
                fac_daily_loads.append(load)
            fac_loads.append(max(fac_daily_loads))
            
        peak_fac_load = max(fac_loads) if fac_loads else 0

        metrics["metrics"] = {
            "student_idle_gaps": total_gaps,
            "energy_utility_score": total_energy,
            "faculty_consecutive_strain": total_consec_strain,
            "faculty_preference_matches": total_pref_matches,
            "peak_faculty_daily_load": peak_fac_load
        }
    else:
        metrics["metrics"] = {
            "student_idle_gaps": None,
            "energy_utility_score": None,
            "faculty_consecutive_strain": None,
            "faculty_preference_matches": None,
            "peak_faculty_daily_load": None
        }

    return metrics

def main():
    print("[RUN] Starting Phase 5 Progressive Objective Activation and Regression tests...")
    
    stages = [
        {"name": "Stage 1: Baseline (Feasibility Only)", "layers": []},
        {"name": "Stage 2: + Compactness", "layers": ["COMPACTNESS"]},
        {"name": "Stage 3: + Energy Matrix", "layers": ["COMPACTNESS", "ENERGY_MATRIX"]},
        {"name": "Stage 4: + Faculty Comfort", "layers": ["COMPACTNESS", "ENERGY_MATRIX", "FACULTY_COMFORT"]},
        {"name": "Stage 5: + Weekly Balance", "layers": ["COMPACTNESS", "ENERGY_MATRIX", "FACULTY_COMFORT", "WEEKLY_BALANCE"]}
    ]

    results = []

    for stage in stages:
        print(f"\n=======================================================")
        print(f"Executing: {stage['name']}")
        print(f"=======================================================")
        
        stage_metrics = run_objective_activation_stage(stage["layers"])
        
        results.append({
            "stage": stage["name"],
            "total_solve_time": stage_metrics["total_solve_time"],
            "metrics": stage_metrics["metrics"]
        })

    # Print final comparative regression report
    print("\n\n=======================================================================")
    print("COMPREHENSIVE MULTI-PHASE REGRESSION TESTING REPORT")
    print("=======================================================================")
    print(f"{'Activation Stage':<35} | {'Solve Time':<10} | {'Idle Gaps':<9} | {'Energy Score':<12} | {'Fac Strain':<10} | {'Pref Match':<10} | {'Peak Load':<9}")
    print("-" * 115)
    
    for res in results:
        m = res["metrics"]
        solve_str = f"{res['total_solve_time']:.4f}s"
        gaps = str(m['student_idle_gaps']) if m['student_idle_gaps'] is not None else "N/A"
        energy = str(m['energy_utility_score']) if m['energy_utility_score'] is not None else "N/A"
        strain = str(m['faculty_consecutive_strain']) if m['faculty_consecutive_strain'] is not None else "N/A"
        pref = str(m['faculty_preference_matches']) if m['faculty_preference_matches'] is not None else "N/A"
        load = str(m['peak_faculty_daily_load']) if m['peak_faculty_daily_load'] is not None else "N/A"
        
        print(f"{res['stage']:<35} | {solve_str:<10} | {gaps:<9} | {energy:<12} | {strain:<10} | {pref:<10} | {load:<9}")
        
    print("=======================================================================\n")

    # Save comparative telemetry log to local JSON
    filepath = "f:/Desktop/Sata Solver/scheduler/diagnostics/report_regression_testing.json"
    with open(filepath, 'w') as f:
        json.dump(results, f, indent=4)
    print(f"[REGRESSION] Regression testing telemetry successfully saved to {filepath}")

if __name__ == "__main__":
    main()
