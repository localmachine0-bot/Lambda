from enum import Enum
from typing import List

from pydantic import BaseModel, Field


class FlightMode(str, Enum):
    """Flight modes for the VTOL system."""

    MULTICOPTER = "MULTICOPTER"
    ASYNC_TILT_TRANSITION = "ASYNC_TILT_TRANSITION"
    LIFT_AND_CRUISE = "LIFT_AND_CRUISE"
    FIXED_WING = "FIXED_WING"


class RotorState(BaseModel):
    """State of a single rotor."""

    rotor_id: int
    phase: float = 0.0
    tilt: float = 0.0
    thrust: float = 0.0
    # Added for asynchronous tilt transition simulation
    target_tilt: float = 0.0
    current_tilt: float = 0.0


class TelemetryData(BaseModel):
    """Telemetry data from the Pixhawk."""

    airspeed: float = 0.0
    altitude: float = 0.0
    battery_voltage: float = 0.0
    current_mode: FlightMode = FlightMode.MULTICOPTER
    rotor_states: List[RotorState] = Field(default_factory=list)


class SafetyStatus(BaseModel):
    """Safety status flags."""

    failsafe_active: bool = False
    airspeed_limit_exceeded: bool = False
    altitude_limit_exceeded: bool = False
    tilt_mismatch_detected: bool = False
