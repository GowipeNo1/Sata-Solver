from ortools.sat.python import cp_model
from typing import Dict, List, Tuple, Any
from scheduler.domain_models.models import Section, TimeSlot

def build_compactness_objective(
    model: cp_model.CpModel, 
    booleans: Dict[Tuple[str, str, int], cp_model.IntVar], 
    sections: List[Section], 
    time_slots: List[TimeSlot],
    periods_per_day: int
) -> Tuple[cp_model.LinearExpr, List[Any]]:
    """
    Objective: Minimize student idle gaps (FREE periods sandwiched between active classes).
    
    Formulation:
      For each section s, day d, period p in [1, periods-2]:
        Let y_p be the boolean active indicator for section s at period p.
        Let A_before_p be a BoolVar active if any class is scheduled before period p.
        Let A_after_p be a BoolVar active if any class is scheduled after period p.
        Let G_p be a BoolVar representing an idle gap at period p.
        
        G_p >= A_before_p + A_after_p + (1 - y_p) - 2
    """
    gap_vars = []
    days = sorted(list(set(ts.day for ts in time_slots)))
    
    for section in sections:
        for day in days:
            # 1. Gather section daily active variables
            daily_vars = []
            for period in range(periods_per_day):
                ts_match = [ts for ts in time_slots if ts.day == day and ts.period == period]
                if not ts_match:
                    continue
                ts = ts_match[0]
                
                # Active if any subject is scheduled for this section in this ts
                active_vars = []
                for sub_id in section.core_subject_ids:
                    occ_key = (section.id, sub_id, ts.id)
                    if occ_key in booleans:
                        active_vars.append(booleans[occ_key])
                        
                is_active = model.NewBoolVar(f"sec_act_{section.id}_d{day}_p{period}")
                if active_vars:
                    model.AddMaxEquality(is_active, active_vars)
                else:
                    model.Add(is_active == 0)
                daily_vars.append(is_active)

            # 2. Add linear idle-gap tracking constraints
            # We check periods 1 to periods_per_day - 2 (non-boundary periods)
            for p in range(1, len(daily_vars) - 1):
                y_p = daily_vars[p]
                
                # A_before_p represents if any period before p is active
                a_before = model.NewBoolVar(f"gap_before_{section.id}_d{day}_p{p}")
                model.AddMaxEquality(a_before, daily_vars[:p])
                
                # A_after_p represents if any period after p is active
                a_after = model.NewBoolVar(f"gap_after_{section.id}_d{day}_p{p}")
                model.AddMaxEquality(a_after, daily_vars[p+1:])
                
                # Gap indicator is active only if before is active, after is active, and current is inactive
                gap_p = model.NewBoolVar(f"gap_{section.id}_d{day}_p{p}")
                
                # G_p >= a_before + a_after + (1 - y_p) - 2
                model.Add(gap_p >= a_before + a_after + (1 - y_p) - 2)
                
                gap_vars.append(gap_p)
                
    # Minimize the sum of all idle-gap variables
    return sum(gap_vars), gap_vars
