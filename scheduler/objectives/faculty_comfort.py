from ortools.sat.python import cp_model
from typing import Dict, List, Tuple, Any
from scheduler.domain_models.models import Faculty, TimeSlot

def build_faculty_comfort_objective(
    model: cp_model.CpModel,
    faculty_active: Dict[Tuple[str, int], cp_model.IntVar],
    faculties: List[Faculty],
    time_slots: List[TimeSlot],
    periods_per_day: int
) -> Tuple[cp_model.LinearExpr, List[Any]]:
    """
    Objective: Optimize faculty comfort.
      1. Minimize consecutive work strain: penalize scheduling faculty for 3 contiguous periods.
      2. Maximize preference matches: reward scheduling within faculty preferred windows.
      
    Returns a unified cost expression to MINIMIZE:
      Cost = ConsecutivePenalties - PreferencesRewards
    """
    consecutive_penalties = []
    preference_rewards = []
    
    days = sorted(list(set(ts.day for ts in time_slots)))
    
    for fac in faculties:
        # 1. Strain Minimization: Penalize 3 consecutive periods of teaching
        # consecutive_penalty >= active[t] + active[t+1] + active[t+2] - 2
        for day in days:
            for p in range(periods_per_day - 2):
                t1 = day * periods_per_day + p
                t2 = t1 + 1
                t3 = t1 + 2
                
                key1 = (fac.id, t1)
                key2 = (fac.id, t2)
                key3 = (fac.id, t3)
                
                if key1 in faculty_active and key2 in faculty_active and key3 in faculty_active:
                    consec_var = model.NewBoolVar(f"fac_consec_{fac.id}_d{day}_p{p}")
                    model.Add(consec_var >= faculty_active[key1] + faculty_active[key2] + faculty_active[key3] - 2)
                    # Penalty weight: 150 per occurrence
                    consecutive_penalties.append(consec_var * 150)

        # 2. Preference Maximization: Reward matching timeslots
        for window in fac.preferred_windows:
            for ts in time_slots:
                if ts.day == window.day and window.start_period <= ts.period <= window.end_period:
                    key = (fac.id, ts.id)
                    if key in faculty_active:
                        # Reward weight: 100 per matched period
                        preference_rewards.append(faculty_active[key] * 100)
                        
    # Total cost to minimize: Penalties (minimize) minus Rewards (maximize)
    total_comfort_cost = sum(consecutive_penalties) - sum(preference_rewards)
    return total_comfort_cost, consecutive_penalties
