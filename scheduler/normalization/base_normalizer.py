import csv
import os
import logging
from typing import List, Dict, Any

# Configure logging for operational warnings
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("IngestionPipeline")

class NormalizationError(ValueError):
    """Raised when critical CSV parsing or data mapping fails."""
    pass

class BaseNormalizer:
    """
    Abstract base class providing schema validation and robust missing-field checks.
    """
    def __init__(self, filename: str):
        self.filename = filename

    def _read_csv(self, data_dir: str) -> List[Dict[str, str]]:
        """Reads CSV file and returns list of dictionaries representing rows."""
        file_path = os.path.join(data_dir, self.filename)
        if not os.path.exists(file_path):
            raise NormalizationError(f"Required input source file '{self.filename}' was not found in: {data_dir}")

        records = []
        try:
            with open(file_path, mode="r", encoding="utf-8-sig") as f:
                reader = csv.DictReader(f)
                if not reader.fieldnames:
                    raise NormalizationError(f"Input file '{self.filename}' is empty or has invalid headers.")
                for row_idx, row in enumerate(reader, start=1):
                    # Clean whitespaces from keys and values
                    cleaned_row = {k.strip(): (v.strip() if v else "") for k, v in row.items() if k}
                    cleaned_row["__row_num__"] = str(row_idx)
                    records.append(cleaned_row)
        except Exception as e:
            if not isinstance(e, NormalizationError):
                raise NormalizationError(f"Failed to read file '{self.filename}': {str(e)}") from e
            raise e
        return records

    def _validate_schema(self, headers: List[str], required_columns: List[str]):
        """Ensures all required columns exist in the CSV headers."""
        missing = [col for col in required_columns if col not in headers]
        if missing:
            raise NormalizationError(
                f"Schema validation failed for '{self.filename}'. Missing required columns: {missing}"
            )
