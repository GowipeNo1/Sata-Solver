from ortools.sat.python import cp_model
from typing import Dict, List, Tuple, Any
from scheduler.domain_models.models import Section, TimeSlot

def build_energy_objective(
    model: cp_model.CpModel, 
    booleans: Dict[Tuple[str, str, int], cp_model.IntVar], 
    sections: List[Section], 
    time_slots: List[TimeSlot],
    subjects_dict: Dict[str, Any]
) -> cp_model.LinearExpr:
    """
    Objective: Maximize cognitive academic quality by scheduling core theory subjects
    (high energy_weight) in high-energy slots (Morning) and de-escalating in late afternoons.
    """
    objective_terms = []
    
    for section in sections:
        for sub_id in section.core_subject_ids:
            subject = subjects_dict[sub_id]
            for ts in time_slots:
                occ_key = (section.id, sub_id, ts.id)
                if occ_key in booleans:
                    b_var = booleans[occ_key]
                    # Scale factor of 100 to handle floats safely in integer CP-SAT solver
                    coeff = int(subject.energy_weight * ts.energy_score * 100.0)
                    objective_terms.append(b_var * coeff)
                    
    return sum(objective_terms)
