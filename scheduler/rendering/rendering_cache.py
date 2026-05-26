from typing import Dict, Any

class RenderingCache:
    """
    Optimizes multi-format exports (PDF, Excel, HTML) by caching rendered
    grid cell structures and layouts.
    """
    def __init__(self):
        # Maps cache_key -> rendered output representation
        self.cache: Dict[str, Any] = {}

    def get(self, key: str) -> Any:
        return self.cache.get(key, None)

    def set(self, key: str, value: Any):
        self.cache[key] = value

    def clear(self):
        self.cache.clear()
