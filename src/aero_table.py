"""
Aero Table Module

Provides static data structures for aerodynamic lookup tables.
"""
from dataclasses import dataclass
from typing import List, Optional

@dataclass
class AeroTableEntry:
    """Represents a single entry in the aerodynamic lookup table."""
    airspeed: float
    alpha: float
    beta: float
    cl: float
    cd: float
    cm: float
    cl_roll: float
    cn_yaw: float
    drag_regen_kw: float
    active_matrix_id: str

    def __post_init__(self):
        """Validate entry data."""
        if self.airspeed < 0:
            raise ValueError("Airspeed cannot be negative")
        if not self.active_matrix_id:
            raise ValueError("Active matrix ID cannot be empty")

class AeroTable:
    """Manages a collection of aerodynamic lookup entries."""
    
    def __init__(self, entries: Optional[List[AeroTableEntry]] = None):
        """
        Initialize the AeroTable.
        
        Args:
            entries: Optional list of AeroTableEntry objects.
        """
        self.entries: List[AeroTableEntry] = entries if entries is not None else []

    def add_entry(self, entry: AeroTableEntry):
        """Add an entry to the table."""
        self.entries.append(entry)

    def get_entry_by_id(self, matrix_id: str) -> Optional[AeroTableEntry]:
        """Retrieve an entry by its active matrix ID."""
        for entry in self.entries:
            if entry.active_matrix_id == matrix_id:
                return entry
        return None

    def get_all_entries(self) -> List[AeroTableEntry]:
        """Return all entries in the table."""
        return self.entries

# Placeholder for global aero table data
AERO_TABLE: List[AeroTableEntry] = []

def get_aero_data() -> List[AeroTableEntry]:
    """Returns the current aero table data."""
    return AERO_TABLE
