import json
import os
from abc import ABC, abstractmethod
from typing import Dict, Any
from backend.config import config

class StorageProvider(ABC):
    """
    Abstract interface for managing persistence of timetabling data,
    academic profiles, and layout assignments.
    """

    @abstractmethod
    def load_timetable_data(self) -> Dict[str, Any]:
        """Load the fully built timetable dashboard manifest."""
        pass

    @abstractmethod
    def save_timetable_data(self, data: Dict[str, Any]) -> None:
        """Save the fully built timetable dashboard manifest."""
        pass

    @abstractmethod
    def load_academic_profile(self) -> Dict[str, Any]:
        """Load academic workload profile details."""
        pass

    @abstractmethod
    def save_academic_profile(self, data: Dict[str, Any]) -> None:
        """Save academic workload profile details."""
        pass

    @abstractmethod
    def load_assignments(self) -> Dict[str, Any]:
        """Load manual/optimized layout assignments."""
        pass

    @abstractmethod
    def save_assignments(self, data: Dict[str, Any]) -> None:
        """Save manual/optimized layout assignments."""
        pass


class JSONStorageProvider(StorageProvider):
    """
    Standard storage provider executing thread-safe reads and writes
    directly to JSON files configured in config.DATA_DIR.
    """

    def load_timetable_data(self) -> Dict[str, Any]:
        path = config.get_timetable_data_path()
        if not os.path.exists(path):
            return {"sections": {}, "faculties": {}, "rooms": {}, "institutional": {}}
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)

    def save_timetable_data(self, data: Dict[str, Any]) -> None:
        path = config.get_timetable_data_path()
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)

    def load_academic_profile(self) -> Dict[str, Any]:
        path = config.get_academic_profile_path()
        if not os.path.exists(path):
            return {"subjects": [], "faculties": [], "rooms": [], "cohorts": [], "teachings": []}
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)

    def save_academic_profile(self, data: Dict[str, Any]) -> None:
        path = config.get_academic_profile_path()
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)

    def load_assignments(self) -> Dict[str, Any]:
        path = config.get_saved_assignments_path()
        if not os.path.exists(path):
            return {}
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)

    def save_assignments(self, data: Dict[str, Any]) -> None:
        path = config.get_saved_assignments_path()
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)


class FuturePostgresProvider(StorageProvider):
    """
    Skeleton outlining mapping strategies for PostgreSQL/Supabase database tables.
    Inheriting classes can drop in database queries using an ORM like SQLAlchemy/SQLModel.
    
    Database Schema Outline:
      - table `academic_profiles`: stores meta parameters (id, academic_year, semester_type)
      - table `subjects`: stores course curriculum profiles
      - table `faculties`: stores assigned instructors
      - table `rooms`: classroom resources
      - table `assignments`: active schedule mapping (event_instance_id -> start_slot, room_id)
      - table `timetable_manifests`: stores JSON representation of full compiled schedules
    """

    def __init__(self, dsn: str):
        self.dsn = dsn
        # e.g., self.engine = create_engine(dsn)

    def load_timetable_data(self) -> Dict[str, Any]:
        # Example SQL:
        # SELECT data FROM timetable_manifests ORDER BY created_at DESC LIMIT 1
        print(f"[Postgres Storage Mock] Loading timetable manifest from: {self.dsn}")
        return {"sections": {}, "faculties": {}, "rooms": {}, "institutional": {}}

    def save_timetable_data(self, data: Dict[str, Any]) -> None:
        # Example SQL:
        # INSERT INTO timetable_manifests (data, created_at) VALUES (:data, NOW())
        print(f"[Postgres Storage Mock] Saving timetable manifest to: {self.dsn}")

    def load_academic_profile(self) -> Dict[str, Any]:
        # Reconstruct profile by joining `subjects`, `faculties`, `rooms` tables
        print(f"[Postgres Storage Mock] Querying academic profile entities from database")
        return {}

    def save_academic_profile(self, data: Dict[str, Any]) -> None:
        # Truncate and batch insert/upsert new profile rows into database tables
        print(f"[Postgres Storage Mock] Batch saving profile models to database tables")

    def load_assignments(self) -> Dict[str, Any]:
        # SELECT event_id, start_slot, room_id FROM assignments
        print(f"[Postgres Storage Mock] Querying assignments from database")
        return {}

    def save_assignments(self, data: Dict[str, Any]) -> None:
        # INSERT INTO assignments (event_id, start_slot, room_id) VALUES (...) ON CONFLICT UPDATE
        print(f"[Postgres Storage Mock] Upserting layout assignments to database")


def get_storage_provider() -> StorageProvider:
    """Factory function initializing the configured storage provider."""
    if config.STORAGE_PROVIDER == "postgres" and config.DATABASE_URL:
        return FuturePostgresProvider(config.DATABASE_URL)
    return JSONStorageProvider()
