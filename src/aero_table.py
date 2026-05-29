from dataclasses import dataclass
from typing import List, Optional


@dataclass
class AeroTableEntry:
    """Represents a single entry in the VSPAERO Aero-Lookup Table."""
    airspeed: float
    alpha: float
    beta: float
    cl: float
    cd: float
    cm: float
    cl_roll: float
    cn: float
    drag_regen_kw: float
    active_matrix_id: str


class AeroTable:
    """Manages a collection of AeroTableEntry objects."""

    def __init__(self):
        self.entries: List[AeroTableEntry] = []

    def add_entry(self, entry: AeroTableEntry) -> None:
        """Add an entry to the table."""
        self.entries.append(entry)

    def get_entry_by_id(self, matrix_id: str) -> Optional[AeroTableEntry]:
        """Retrieve an entry by its Active_Matrix_ID."""
        for entry in self.entries:
            if entry.active_matrix_id == matrix_id:
                return entry
        return None

    def get_all_entries(self) -> List[AeroTableEntry]:
        """Return all entries in the table."""
        return self.entries.copy()
