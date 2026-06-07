from typing import List

from backend.domain.models import FlightMode, RotorState, SafetyStatus, TelemetryData


class SafetySupervisor:
    """
    Companion Safety Supervisor.
    Monitors telemetry data and enforces safety limits.
    """

    def __init__(
        self,
        max_airspeed: float = 20.0,
        min_altitude: float = 0.0,
        max_altitude: float = 100.0,
        max_tilt_mismatch: float = 5.0,
    ) -> None:
        self.max_airspeed = max_airspeed
        self.min_altitude = min_altitude
        self.max_altitude = max_altitude
        self.max_tilt_mismatch = max_tilt_mismatch
        self.safety_status = SafetyStatus()

    def check_safety(
        self,
        telemetry: TelemetryData,
        rotor_states: List[RotorState],
        current_mode: FlightMode,
    ) -> SafetyStatus:
        """
        Check safety conditions based on current telemetry and rotor states.
        """
        airspeed_exceeded = telemetry.airspeed > self.max_airspeed
        altitude_exceeded = (
            telemetry.altitude < self.min_altitude
            or telemetry.altitude > self.max_altitude
        )
        tilt_mismatch_detected = False

        # Tilt mismatch is only relevant if the mode expects uniform tilt.
        # LIFT_AND_CRUISE intentionally has mixed tilts (0 and 90), so we skip this check.
        # ASYNC_TILT_TRANSITION is a transition mode where tilts are intentionally different,
        # so we also skip tilt mismatch check during this mode to allow transition to complete.
        if current_mode not in (
            FlightMode.LIFT_AND_CRUISE,
            FlightMode.ASYNC_TILT_TRANSITION,
        ) and rotor_states:
            tilts = [rotor.current_tilt for rotor in rotor_states]
            max_tilt = max(tilts)
            min_tilt = min(tilts)
            tilt_mismatch = max_tilt - min_tilt
            tilt_mismatch_detected = tilt_mismatch > self.max_tilt_mismatch

        failsafe_active = airspeed_exceeded or altitude_exceeded or tilt_mismatch_detected

        self.safety_status = SafetyStatus(
            failsafe_active=failsafe_active,
            airspeed_limit_exceeded=airspeed_exceeded,
            altitude_limit_exceeded=altitude_exceeded,
            tilt_mismatch_detected=tilt_mismatch_detected,
        )
        return self.safety_status

    def is_safe_to_transition(
        self, target_mode: FlightMode, current_safety_status: SafetyStatus
    ) -> bool:
        """
        Check if it is safe to transition to the target mode.
        Prevents mode transitions if any safety limit is currently exceeded,
        including tilt mismatch or failsafe state.
        """
        # Reject transition if failsafe is active (covers airspeed, altitude, tilt mismatch)
        # or if tilt mismatch is explicitly detected.
        return not (current_safety_status.failsafe_active or current_safety_status.tilt_mismatch_detected)
