"""
Pixhawk Command Module

Handles communication with the Pixhawk flight controller, including safety checks
and telemetry state management (tilt mismatch, failsafe, airspeed, altitude).
"""
from enum import Enum
from dataclasses import dataclass


class Safety(Enum):
    """Safety status of the system."""
    NORMAL = "NORMAL"
    CAUTION = "CAUTION"
    WARNING = "WARNING"
    CRITICAL = "CRITICAL"


class PixhawkTelemetry:
    """
    Manages the current telemetry state from the Pixhawk flight controller.
    """
    # Minimum airspeed required for forward flight phases (m/s)
    MIN_AIRSPEED_FOR_FORWARD_FLIGHT = 5.0
    # Minimum altitude required for certain flight phases (m)
    MIN_ALTITUDE = 2.0

    def __init__(self):
        self._failsafe: bool = False
        self._tilt_mismatch: bool = False
        self._safety: Safety = Safety.NORMAL
        self._airspeed: float = 0.0
        self._altitude: float = 0.0

    @property
    def failsafe(self) -> bool:
        """Returns True if the system is in a failsafe state."""
        return self._failsafe

    @failsafe.setter
    def failsafe(self, value: bool):
        """Sets the failsafe state."""
        self._failsafe = value
        self._update_safety()

    @property
    def failsafe_active(self) -> bool:
        """
        Returns True if the Pixhawk failsafe is currently active.
        This is an alias for `failsafe` for clarity in safety checks.
        """
        return self._failsafe

    @property
    def tilt_mismatch(self) -> bool:
        """Returns True if there is a tilt mismatch detected."""
        return self._tilt_mismatch

    @tilt_mismatch.setter
    def tilt_mismatch(self, value: bool):
        """Sets the tilt mismatch state."""
        self._tilt_mismatch = value
        self._update_safety()

    @property
    def airspeed(self) -> float:
        """Returns the current airspeed in m/s."""
        return self._airspeed

    @airspeed.setter
    def airspeed(self, value: float):
        """Sets the current airspeed."""
        self._airspeed = value

    @property
    def altitude(self) -> float:
        """Returns the current altitude in meters."""
        return self._altitude

    @altitude.setter
    def altitude(self, value: float):
        """Sets the current altitude."""
        self._altitude = value

    @property
    def safety(self) -> Safety:
        """Returns the current calculated safety status."""
        return self._safety

    def _update_safety(self):
        """
        Updates the internal safety status based on failsafe and tilt mismatch states.
        Failsafe or Tilt Mismatch generally leads to CRITICAL or WARNING status.
        """
        if self._failsafe or self._tilt_mismatch:
            self._safety = Safety.CRITICAL
        else:
            self._safety = Safety.NORMAL

    def is_mode_entry_allowed(self, target_phase: str = "") -> bool:
        """
        Checks if a new mode can be entered based on current telemetry.
        Returns False if failsafe is active, tilt mismatch is detected, airspeed is
        insufficient for the target phase, or altitude is insufficient.

        Args:
            target_phase: The phase the system is trying to enter.
                          If the phase implies forward flight (e.g., TRANSITION, CRUISE),
                          airspeed must be above the minimum threshold.
                          Altitude must be above the minimum threshold for any phase entry
                          to ensure safety (altitude 부족 시 진입 거부).
        """
        # Phase Goal: Pixhawk failsafe active이면 진입 거부
        if self.failsafe_active:
            return False
            
        if self._tilt_mismatch:
            return False

        # Global altitude check: Reject entry if altitude is insufficient
        # This implements the phase goal: "altitude 부족 시 진입 거부"
        if self._altitude < self.MIN_ALTITUDE:
            return False

        # Define phases that require forward flight airspeed
        forward_flight_phases = ["TRANSITION", "CRUISE", "GLIDE"]

        if target_phase in forward_flight_phases:
            if self._airspeed < self.MIN_AIRSPEED_FOR_FORWARD_FLIGHT:
                return False

        return True


@dataclass
class PixhawkCommand:
    """
    Represents a command to be sent to the Pixhawk flight controller.
    
    The `allow_output` property determines if the command is permitted to be
    executed based on the current safety status.
    """
    safety: Safety = Safety.NORMAL
    
    @property
    def allow_output(self) -> bool:
        """
        Returns True only if the safety status is NORMAL or CAUTION.
        
        Returns:
            bool: True if output is allowed, False otherwise.
        """
        return self.safety in (Safety.NORMAL, Safety.CAUTION)