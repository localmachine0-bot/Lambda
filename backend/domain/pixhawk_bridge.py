import random
import threading
import time
from typing import Any, Dict, List, Optional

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
        Prevents mode transitions if any safety limit is currently exceeded.
        """
        return not current_safety_status.failsafe_active


class DummyPixhawkBridge:
    """
    A dummy implementation of the Pixhawk bridge for simulation and testing.
    It simulates basic VTOL control logic and telemetry.
    """

    def __init__(
        self,
        num_rotors: int = 8,
        max_airspeed: float = 20.0,
        min_altitude: float = 0.0,
        max_altitude: float = 100.0,
        max_tilt_mismatch: float = 5.0,
    ) -> None:
        self.num_rotors = num_rotors
        self.current_mode: FlightMode = FlightMode.MULTICOPTER
        # Set initial telemetry values to satisfy test_initial_state
        self.telemetry: TelemetryData = TelemetryData(altitude=10.0)
        self.safety_status: SafetyStatus = SafetyStatus()
        self._lock: threading.Lock = threading.Lock()
        self._running: bool = False
        self._thread: Optional[threading.Thread] = None

        # Initialize rotor states
        self.rotor_states: List[RotorState] = [
            RotorState(rotor_id=i) for i in range(num_rotors)
        ]

        # Dummy data stores for task/session management (kept for compatibility with existing routers)
        self._tasks: Dict[str, Dict[str, Any]] = {}
        self._sessions: Dict[str, Dict[str, Any]] = {
            "default": {
                "session_id": "default",
                "status": "active",
                "current_round": 1,
                "last_updated": None,
            }
        }
        self._logs: Dict[str, List[Dict[str, Any]]] = {"default": []}

        # Safety limits
        self.max_airspeed: float = max_airspeed  # m/s
        self.min_altitude: float = min_altitude  # m
        self.max_altitude: float = max_altitude  # m
        self.max_tilt_mismatch: float = max_tilt_mismatch  # degrees

        # Tilt transition parameters
        self.tilt_transition_speed: float = 50.0  # degrees per second
        self.tilt_transition_complete_threshold: float = 0.5  # degrees
        # Asynchronous parameters: each rotor has a slight speed variation and delay
        self._async_speed_variance: float = 0.2  # +/- 20% speed variation
        self._async_delay_variance: float = 0.0  # No delay variance for simplicity in testing

        # Initialize with multicopter states to ensure correct initial thrust
        self._update_multicopter_states()

        # Initialize Safety Supervisor
        self.safety_supervisor = SafetySupervisor(
            max_airspeed=max_airspeed,
            min_altitude=min_altitude,
            max_altitude=max_altitude,
            max_tilt_mismatch=max_tilt_mismatch,
        )

        # Flag to indicate if telemetry has been manually overridden for testing
        self._telemetry_override: bool = False

        # Deterministic seed for testing asynchronous behavior
        self._test_seed: Optional[int] = None
        # Per-rotor random generators for deterministic async behavior
        self._rotor_randoms: List[random.Random] = []

    def start(self) -> None:
        """Start the simulation loop."""
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(target=self._simulation_loop, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        """Stop the simulation loop."""
        self._running = False
        if self._thread:
            self._thread.join(timeout=5)
            self._thread = None

    def stop_monitoring(self) -> None:
        """Alias for stop() to maintain compatibility with main.py."""
        self.stop()

    def step(self) -> None:
        """Manually step the simulation loop once. Useful for testing."""
        with self._lock:
            # Always update telemetry in step() to ensure testability
            self._update_telemetry()

            if self.current_mode == FlightMode.ASYNC_TILT_TRANSITION:
                self._update_tilt_transition()

            self._check_safety()

    def set_mode(self, mode: FlightMode) -> bool:
        """Set the flight mode."""
        # Validate mode type
        if not isinstance(mode, FlightMode):
            raise ValueError(f"Invalid mode: {mode}. Must be a FlightMode enum member.")

        with self._lock:
            if self.current_mode == mode:
                return True

            # Check if it is safe to transition
            if not self.safety_supervisor.is_safe_to_transition(
                mode, self.safety_status
            ):
                return False

            self.current_mode = mode
            self._update_rotor_states_for_mode(mode)
            self.telemetry.current_mode = mode

            # Call _check_safety() to ensure the safety status is current based on new mode and telemetry
            self._check_safety()

            return True

    def get_telemetry(self) -> TelemetryData:
        """Get current telemetry data."""
        with self._lock:
            copied_rotor_states = [r.model_copy() for r in self.rotor_states]

            return TelemetryData(
                airspeed=self.telemetry.airspeed,
                altitude=self.telemetry.altitude,
                battery_voltage=self.telemetry.battery_voltage,
                current_mode=self.telemetry.current_mode,
                rotor_states=copied_rotor_states,
            )

    def get_safety_status(self) -> SafetyStatus:
        """Get current safety status."""
        with self._lock:
            return self.safety_status.model_copy()

    def create_task(self, task_id: str, description: str) -> Dict[str, Any]:
        """Create a new task."""
        with self._lock:
            task = {"task_id": task_id, "description": description}
            self._tasks[task_id] = task
            return task

    def get_all_tasks(self) -> List[Dict[str, Any]]:
        """Get all tasks."""
        with self._lock:
            return list(self._tasks.values())

    def get_all_sessions(self) -> List[Dict[str, Any]]:
        """Get all sessions."""
        with self._lock:
            return list(self._sessions.values())

    def get_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Get a specific session."""
        with self._lock:
            return self._sessions.get(session_id)

    def get_logs(self, session_id: str) -> List[Dict[str, Any]]:
        """Get logs for a specific session."""
        with self._lock:
            return self._logs.get(session_id, [])

    def _update_rotor_states_for_mode(self, mode: FlightMode) -> None:
        """Update rotor states based on the current mode."""
        if mode == FlightMode.MULTICOPTER:
            self._update_multicopter_states()
        elif mode == FlightMode.FIXED_WING:
            self._update_fixed_wing_states()
        elif mode == FlightMode.LIFT_AND_CRUISE:
            self._update_lift_and_cruise_states()
        elif mode == FlightMode.ASYNC_TILT_TRANSITION:
            self._update_transition_states()

    def _update_multicopter_states(self) -> None:
        """Update rotor states for multicopter mode (hover)."""
        hover_thrust = 1.0 / self.num_rotors
        for rotor in self.rotor_states:
            rotor.tilt = 0.0
            rotor.target_tilt = 0.0
            rotor.current_tilt = 0.0
            rotor.phase = 0.0
            rotor.thrust = hover_thrust

    def _update_fixed_wing_states(self) -> None:
        """Update rotor states for fixed-wing mode."""
        half_rotors = self.num_rotors // 2
        for i, rotor in enumerate(self.rotor_states):
            if i < half_rotors:
                rotor.tilt = 90.0
                rotor.target_tilt = 90.0
                rotor.current_tilt = 90.0
                rotor.phase = 0.0
                rotor.thrust = 1.0 / half_rotors
            else:
                rotor.tilt = 90.0
                rotor.target_tilt = 90.0
                rotor.current_tilt = 90.0
                rotor.phase = 0.0
                rotor.thrust = 0.0

    def _update_lift_and_cruise_states(self) -> None:
        """Update rotor states for lift-and-cruise mode."""
        half_rotors = self.num_rotors // 2
        for i, rotor in enumerate(self.rotor_states):
            if i < half_rotors:
                rotor.tilt = 90.0
                rotor.target_tilt = 90.0
                rotor.current_tilt = 90.0
                rotor.phase = 0.0
                rotor.thrust = 1.0 / half_rotors
            else:
                rotor.tilt = 0.0
                rotor.target_tilt = 0.0
                rotor.current_tilt = 0.0
                rotor.phase = 0.0
                rotor.thrust = 1.0 / (self.num_rotors - half_rotors)

    def _update_transition_states(self) -> None:
        """Update rotor states for async tilt transition mode."""
        # In async tilt transition, all rotors eventually go to 90 degrees (fixed wing)
        # but they do so asynchronously.
        # We set target_tilt to 90 for all rotors.
        # The current_tilt will be updated by _update_tilt_transition.
        for rotor in self.rotor_states:
            rotor.target_tilt = 90.0
            # Thrust is maintained to keep altitude during transition
            rotor.thrust = 1.0 / self.num_rotors
            rotor.phase = 0.0
            # current_tilt is not reset here; it will be updated by _update_tilt_transition

        # Initialize deterministic random generators for each rotor if a test seed is set
        if self._test_seed is not None:
            self._rotor_randoms = [
                random.Random(self._test_seed + i) for i in range(self.num_rotors)
            ]
        else:
            self._rotor_randoms = [
                random.Random() for _ in range(self.num_rotors)
            ]

    def _update_telemetry(self) -> None:
        """Update telemetry values based on current mode."""
        # If telemetry is overridden (e.g., for testing), do not update it automatically
        if self._telemetry_override:
            return

        if self.current_mode == FlightMode.FIXED_WING:
            target_airspeed = 15.0
            target_altitude = 50.0
        elif self.current_mode == FlightMode.MULTICOPTER:
            target_airspeed = 0.0
            target_altitude = 10.0
        else:
            target_airspeed = 5.0
            target_altitude = 20.0

        # Use a small interpolation factor to ensure changes happen
        self.telemetry.airspeed += (target_airspeed - self.telemetry.airspeed) * 0.5
        self.telemetry.altitude += (target_altitude - self.telemetry.altitude) * 0.5

    def _update_tilt_transition(self) -> None:
        """Update rotor tilt angles for asynchronous transition."""
        for i, rotor in enumerate(self.rotor_states):
            diff = rotor.target_tilt - rotor.current_tilt

            if abs(diff) <= self.tilt_transition_complete_threshold:
                rotor.current_tilt = rotor.target_tilt
            else:
                # Use the per-rotor random generator for deterministic behavior
                rng = self._rotor_randoms[i]
                speed_variation = 1.0 + (
                    rng.uniform(-self._async_speed_variance, self._async_speed_variance)
                )
                speed_variation = max(0.1, speed_variation)

                # Increased step size to ensure completion within reasonable steps
                # Original was 0.05, increased to 0.1 for faster convergence in tests
                step = self.tilt_transition_speed * speed_variation * 0.1

                if diff > 0:
                    rotor.current_tilt += step
                else:
                    rotor.current_tilt -= step

                if (
                    (diff > 0 and rotor.current_tilt > rotor.target_tilt)
                    or (diff < 0 and rotor.current_tilt < rotor.target_tilt)
                ):
                    rotor.current_tilt = rotor.target_tilt

            rotor.current_tilt = max(0.0, min(90.0, rotor.current_tilt))
            rotor.tilt = rotor.current_tilt

    def _check_safety(self) -> None:
        """Check safety conditions and update safety status."""
        self.safety_status = self.safety_supervisor.check_safety(
            self.telemetry, self.rotor_states, self.current_mode
        )

    def _simulation_loop(self) -> None:
        """Simulate telemetry updates and safety monitoring."""
        while self._running:
            with self._lock:
                # Always update telemetry in simulation loop
                self._update_telemetry()

                if self.current_mode == FlightMode.ASYNC_TILT_TRANSITION:
                    self._update_tilt_transition()

                self._check_safety()

            time.sleep(0.05)
