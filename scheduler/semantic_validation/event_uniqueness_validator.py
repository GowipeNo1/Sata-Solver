from typing import List
from scheduler.domain_models.canonical_ontology import InstitutionalEvent

class EventUniquenessValidator:
    """
    Checks that no duplicate InstitutionalEvent instances are defined in the system.
    """
    @staticmethod
    def validate_uniqueness(events: List[InstitutionalEvent]) -> int:
        """
        Returns the count of duplicate event identifiers discovered.
        """
        if not events:
            return 0
            
        seen_ids = set()
        duplicate_count = 0
        
        for event in events:
            if not event.id or not event.identity:
                # Invalid event state, skip or treat as duplicate/invalid
                duplicate_count += 1
                continue
                
            # Verify the canonical ID property matches the computed ID
            computed_id = event.identity.canonical_id
            if event.id != computed_id:
                duplicate_count += 1
                continue
                
            if event.id in seen_ids:
                duplicate_count += 1
            else:
                seen_ids.add(event.id)
                
        return duplicate_count

