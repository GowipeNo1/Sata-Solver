from ortools.sat.python import cp_model
from typing import Dict, List, Tuple, Any
from scheduler.domain_models.models import Faculty, Section, TimeSlot

def build_weekly_balance_objective(
    model: cp_model.CpModel,
    faculty_active: Dict[Tuple[str, int], cp_model.IntVar],
    section_active: Dict[Tuple[str, int], cp_model.IntVar],
    faculties: List[Faculty],
    sections: List[Section],
    time_slots: List[TimeSlot],
    periods_per_day: int
) -> Tuple[cp_model.LinearExpr, List[cp_model.IntVar]]:
    """
    Objective: Workload leveling and weekly balance.
      Minimizes the peak daily teaching hours (MaxDailyLoad) for both faculties 
      and sections to prevent clustering of all classes on a single day.
      
    Formulation:
      For each faculty f:
        H_f_d = Sum_{p} active[f, d, p]
        H_f_d <= MaxDailyLoad_f  forall d
        Minimize Sum_f MaxDailyLoad_f
    """
    balance_terms = []
    days = sorted(list(set(ts.day for ts in time_slots)))
    
    # 1. Faculty Workload Leveling
    for fac in faculties:
        # Maximum daily load variable for this faculty
        max_load = model.NewIntVar(0, periods_per_day, f"fac_max_load_{fac.id}")
        
        for day in days:
            daily_active_vars = []
            for p in range(periods_per_day):
                t = day * periods_per_day + p
                key = (fac.id, t)
                if key in faculty_active:
                    daily_active_vars.append(faculty_active[key])
                    
            if daily_active_vars:
                # Load on this specific day
                day_load = sum(daily_active_vars)
                # Enforce max_load upper bound
                model.Add(day_load <= max_load)
                
        # Scale max_load to balance weight
        balance_terms.append(max_load * 200)

    # 2. Student Workload Leveling
    for sec in sections:
        max_load_sec = model.NewIntVar(0, periods_per_day, f"sec_max_load_{sec.id}")
        
        for day in days:
            daily_active_vars = []
            for p in range(periods_per_day):
                t = day * periods_per_day + p
                key = (sec.id, t)
                if key in section_active:
                    daily_active_vars.append(section_active[key])
                    
            if daily_active_vars:
                day_load = sum(daily_active_vars)
                model.Add(day_load <= max_load_sec)
                
        balance_terms.append(max_load_sec * 200)

    return sum(balance_terms), balance_terms
