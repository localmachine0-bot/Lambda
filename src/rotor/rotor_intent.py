"""
Rotor Intent Module

Defines data structures for rotor control intents.
"""
from dataclasses import dataclass
from typing import List

@dataclass
class RotorIntent:
    """Represents the control intent for a single rotor."""
    thrust_cmd: float = 0.0
    roll_intent: float = 0.0
    pitch_intent: float = 0.0
    yaw_intent: float = 0.0
    tilt_deg: float = 90.0  # Default to vertical for VTOL

    def __post_init__(self):
        """Validate intent data."""
        if self.tilt_deg < 0 or self.tilt_deg > 180:
            raise ValueError("Tilt angle must be between 0 and 180 degrees")


class RotorIntents:
    """Manages control intents for 8 rotors."""
    
    def __init__(self):
        """Initialize RotorIntents with 8 default RotorIntent objects."""
        self.rotors: List[RotorIntent] = [RotorIntent() for _ in range(8)]

    def set_all_thrust(self, thrust: float):
        """Set thrust command for all rotors."""
        for rotor in self.rotors:
            rotor.thrust_cmd = thrust

    def set_all_tilt(self, tilt: float):
        """Set tilt angle for all rotors."""
        for rotor in self.rotors:
            rotor.tilt_deg = tilt

    def get_thrust_sum(self) -> float:
        """Calculate the sum of all rotor thrust commands."""
        return sum(r.thrust_cmd for r in self.rotors)
