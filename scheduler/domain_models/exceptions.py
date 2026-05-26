class DomainValidationError(ValueError):
    """Raised when scheduling domain rules are violated during model validation."""
    def __init__(self, message: str, entity_id: str = None):
        self.entity_id = entity_id
        super().__init__(f"[Entity ID: {entity_id}] {message}" if entity_id else message)
