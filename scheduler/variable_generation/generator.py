from ortools.sat.python import cp_model
from typing import Dict, List, Tuple
from scheduler.domain_models.core import Subject, SubjectType, Section, TimeSlot

class VariableGenerator:
    """
    Responsible for deterministic CP-SAT variable creation based on Subject Types.
    """
    def __init__(self, model: cp_model.CpModel, sections: List[Section], time_slots: List[TimeSlot]):
        self.model = model
        self.sections = sections
        self.time_slots = time_slots
        
        # Maps (section_id, subject_id, time_slot_id) -> cp_model.BoolVar
        self.booleans: Dict[Tuple[str, str, int], cp_model.IntVar] = {}
        
        # Maps (section_id, subject_id) -> List of interval vars (for labs/contiguous)
        self.intervals: Dict[Tuple[str, str], List[cp_model.IntervalVar]] = {}
        
        # Synchronization registry for 'J' type subjects
        # Maps sync_group -> master interval var or boolean var
        self.sync_registry: Dict[str, Dict] = {}

    def generate(self):
        """Generates all variables required for the given sections and subjects."""
        for section in self.sections:
            for subject in section.subject_requirements:
                if subject.type == SubjectType.THEORY:
                    self._generate_theory(section, subject)
                elif subject.type == SubjectType.PRACTICAL:
                    self._generate_practical(section, subject)
                elif subject.type == SubjectType.JOINT:
                    self._generate_joint(section, subject)
        return self.booleans, self.intervals, self.sync_registry

    def _generate_theory(self, section: Section, subject: Subject):
        """Generates optional boolean variables for standalone theory intervals."""
        for ts in self.time_slots:
            var_name = f"T_{section.id}_{subject.id}_ts{ts.id}"
            b_var = self.model.NewBoolVar(var_name)
            self.booleans[(section.id, subject.id, ts.id)] = b_var
            
        # The sum of booleans must equal weekly_hours (handled in constraints phase, 
        # but we can do it here for structural integrity if desired, keeping it here for simplicity)
        vars_for_subject = [self.booleans[(section.id, subject.id, ts.id)] for ts in self.time_slots]
        self.model.Add(sum(vars_for_subject) == subject.weekly_hours)

    def _generate_practical(self, section: Section, subject: Subject):
        """Generates interval variables for mandatory contiguous multi-hour lab blocks."""
        # For a lab, it needs 'weekly_hours' which are divided into blocks of 'contiguous_required'
        num_blocks = subject.weekly_hours // subject.contiguous_required
        
        self.intervals[(section.id, subject.id)] = []
        for i in range(num_blocks):
            start_var = self.model.NewIntVar(0, len(self.time_slots) - subject.contiguous_required, f"P_start_{section.id}_{subject.id}_b{i}")
            end_var = self.model.NewIntVar(0, len(self.time_slots), f"P_end_{section.id}_{subject.id}_b{i}")
            size_var = self.model.NewIntVar(subject.contiguous_required, subject.contiguous_required, f"P_size_{section.id}_{subject.id}_b{i}")
            
            interval_var = self.model.NewIntervalVar(start_var, size_var, end_var, f"P_interval_{section.id}_{subject.id}_b{i}")
            self.intervals[(section.id, subject.id)].append(interval_var)

    def _generate_joint(self, section: Section, subject: Subject):
        """Generates synchronized markers for shared start markers and simultaneous scheduling."""
        group = subject.synchronization_group
        if not group:
            raise ValueError(f"Joint subject {subject.id} missing synchronization_group.")
            
        # If the sync master hasn't been created yet, create it.
        if group not in self.sync_registry:
            self.sync_registry[group] = {}
            for ts in self.time_slots:
                master_var_name = f"J_master_{group}_ts{ts.id}"
                self.sync_registry[group][ts.id] = self.model.NewBoolVar(master_var_name)
                
            master_vars = [self.sync_registry[group][ts.id] for ts in self.time_slots]
            self.model.Add(sum(master_vars) == subject.weekly_hours)

        # Map this section's subject to the master boolean variables
        for ts in self.time_slots:
            var_name = f"J_slave_{section.id}_{subject.id}_ts{ts.id}"
            b_var = self.model.NewBoolVar(var_name)
            self.booleans[(section.id, subject.id, ts.id)] = b_var
            # Force identical scheduling
            self.model.Add(b_var == self.sync_registry[group][ts.id])
