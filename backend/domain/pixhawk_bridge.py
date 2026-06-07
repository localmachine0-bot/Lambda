import random
import threading
import time
from typing import Any, Dict, List, Optional

from backend.domain.models import FlightMode, RotorState, SafetyStatus, TelemetryData
from backend.domain.safety_supervisor import SafetySupervisor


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
        # Set initial telemetry values to satisfy tests
        self.telemetry: TelemetryData = TelemetryData(altitude=10.0, airspeed=0.0)
        self.safety_status: SafetyStatus = SafetyStatus()
        self._lock: threading.Lock = threading.Lock()
        self._running: bool = False
        self._thread: Optional[threading.Thread] = None

        # Control intents (Phase 2 & 6)
        self.throttle: float = 1.0
        self.roll_intent: float = 0.0
        self.pitch_intent: float = 0.0
        self.yaw_intent: float = 0.0
        self.forward_thrust_intent: float = 0.0

        # Asynchronous transition state machine (Phase 5)
        self.transition_state: Optional[str] = None
        self.transition_steps: int = 0

        # Safety supervisor output enable (Phase 6)
        self.allow_output: bool = True

        # Initialize rotor states
        self.rotor_states: List[RotorState] = [
            RotorState(rotor_id=i) for i in range(num_rotors)
        ]

        # Dummy data stores for task/session management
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
        self._async_speed_variance: float = 0.2  # +/- 20% speed variation

        # Initialize with multicopter states to ensure correct initial thrust/tilt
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
        """Alias for stop() to maintain compatibility."""
        self.stop()

    def step(self) -> None:
        """Manually step the simulation loop once. Useful for testing."""
        with self._lock:
            # Always update telemetry and run safety first so current state is accurate
            self._update_telemetry()
            self._check_safety()

            if self.current_mode == FlightMode.ASYNC_TILT_TRANSITION:
                self._update_tilt_transition()
                # Run safety check again in case rotor tilts changed mismatch status
                self._check_safety()

    def set_control_intents(
        self,
        throttle: float = 1.0,
        roll: float = 0.0,
        pitch: float = 0.0,
        yaw: float = 0.0,
        forward_thrust: float = 0.0,
    ) -> None:
        """Set control intents and update rotor states."""
        with self._lock:
            self.throttle = throttle
            self.roll_intent = roll
            self.pitch_intent = pitch
            self.yaw_intent = yaw
            self.forward_thrust_intent = forward_thrust
            self._update_rotor_states_for_mode(self.current_mode)

    def set_mode(self, mode: FlightMode) -> bool:
        """Set the flight mode."""
        if not isinstance(mode, FlightMode):
            raise ValueError(f"Invalid mode: {mode}. Must be a FlightMode enum member.")

        with self._lock:
            if self.current_mode == mode:
                return True

            # Guard FIXED_WING mode (Phase 4)
            if mode == FlightMode.FIXED_WING and (
                self.telemetry.airspeed < 15.0
                or self.telemetry.altitude < 10.0
                or self.safety_status.failsafe_active
            ):
                return False

            # Check if it is safe to transition generally
            self._check_safety()
            if not self.safety_supervisor.is_safe_to_transition(
                mode, self.safety_status
            ):
                return False

            self.current_mode = mode
            self._update_rotor_states_for_mode(mode)
            self.telemetry = self.telemetry.model_copy(update={"current_mode": mode})

            # Reset transition state if leaving transition mode
            if mode != FlightMode.ASYNC_TILT_TRANSITION:
                self.transition_state = None
                self.transition_steps = 0

            # Call _update_telemetry() immediately
            self._update_telemetry()

            # Call _check_safety()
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

        # Enforce allow_output: if False, override thrust to 0.0 (safe state)
        if not self.allow_output:
            for rotor in self.rotor_states:
                rotor.thrust = 0.0

    def _update_multicopter_states(self) -> None:
        """Update rotor states for multicopter mode (hover).

        In MULTICOPTER mode:
        - All rotors are tilted to 90 degrees (vertical thrust).
        - Phase is set to 1.0 (THRUST).
        - Thrust responds to throttle (collective lift).
        - Roll/pitch/yaw intent is only applied to the outer group (0, 1, 6, 7) differentially.
        """
        collective_lift = self.throttle / self.num_rotors
        for i, rotor in enumerate(self.rotor_states):
            rotor.tilt = 90.0
            rotor.target_tilt = 90.0
            rotor.current_tilt = 90.0
            rotor.phase = 1.0  # THRUST

            if i in (0, 1, 6, 7):  # Outer group (differential mixing)
                if i == 0:    # FL
                    raw_thrust = collective_lift + self.roll_intent + self.pitch_intent - self.yaw_intent
                elif i == 1:  # FR
                    raw_thrust = collective_lift - self.roll_intent + self.pitch_intent + self.yaw_intent
                elif i == 6:  # RL
                    raw_thrust = collective_lift + self.roll_intent - self.pitch_intent + self.yaw_intent
                else:         # i == 7, RR
                    raw_thrust = collective_lift - self.roll_intent - self.pitch_intent - self.yaw_intent
                rotor.thrust = max(0.0, min(1.0, raw_thrust))
            else:  # Inner group (ignores attitude intents)
                rotor.thrust = max(0.0, min(1.0, collective_lift))

    def _update_fixed_wing_states(self) -> None:
        """Update rotor states for fixed-wing mode.

        In FIXED_WING mode:
        - All rotors are tilted to 0 degrees (forward thrust).
        - Outer group (0, 1, 6, 7) phase is set to 1.0 (THRUST) with throttle.
        - Inner group (2, 3, 4, 5) phase is set to 0.0 (IDLE) with thrust = 0.0.
        """
        for i, rotor in enumerate(self.rotor_states):
            rotor.tilt = 0.0
            rotor.target_tilt = 0.0
            rotor.current_tilt = 0.0

            if i in (0, 1, 6, 7):  # Outer group
                rotor.phase = 1.0  # THRUST
                rotor.thrust = max(
                    0.0,
                    min(
                        1.0,
                        (self.throttle / 4.0)
                        + 0.1
                        * (self.roll_intent + self.pitch_intent + self.yaw_intent),
                    ),
                )
            else:  # Inner group
                rotor.phase = 0.0  # IDLE
                rotor.thrust = 0.0

    def _update_lift_and_cruise_states(self) -> None:
        """Update rotor states for lift-and-cruise mode.

        In LIFT_AND_CRUISE mode:
        - Outer group (0, 1, 6, 7): Tilt 0 degrees (forward thrust).
        - Inner group (2, 3, 4, 5): Tilt 90 degrees (vertical lift).
        - All phases = 1.0 (THRUST).
        - Outer rotors thrust is driven by forward_thrust_intent only.
        - Inner rotors thrust is driven by throttle and differential roll/pitch/yaw intents.
        """
        # Distribute forward thrust to outer rotors (4 rotors)
        forward_thrust_per_rotor = self.forward_thrust_intent / 4.0
        # Distribute collective lift to inner rotors (4 rotors)
        lift_per_rotor = self.throttle / 4.0

        for i, rotor in enumerate(self.rotor_states):
            rotor.phase = 1.0  # THRUST

            if i in (0, 1, 6, 7):  # Outer group (forward thrust only)
                rotor.tilt = 0.0
                rotor.target_tilt = 0.0
                rotor.current_tilt = 0.0
                rotor.thrust = max(0.0, min(1.0, forward_thrust_per_rotor))
            else:  # Inner group (collective lift + differential mixing)
                rotor.tilt = 90.0
                rotor.target_tilt = 90.0
                rotor.current_tilt = 90.0
                if i == 2:    # FL-like
                    raw_thrust = lift_per_rotor + self.roll_intent + self.pitch_intent - self.yaw_intent
                elif i == 3:  # FR-like
                    raw_thrust = lift_per_rotor - self.roll_intent + self.pitch_intent + self.yaw_intent
                elif i == 4:  # RL-like
                    raw_thrust = lift_per_rotor + self.roll_intent - self.pitch_intent + self.yaw_intent
                else:         # i == 5, RR-like
                    raw_thrust = lift_per_rotor - self.roll_intent - self.pitch_intent - self.yaw_intent
                rotor.thrust = max(0.0, min(1.0, raw_thrust))

    def _update_transition_states(self) -> None:
        """Update rotor states for async tilt transition mode."""
        # Initialize state machine parameters
        self.transition_state = "INNER_TILT_FORWARD"
        self.transition_steps = 0

        # Initial targets: Inner rotors to 0.0, Outer rotors to 90.0
        for i, rotor in enumerate(self.rotor_states):
            rotor.phase = 1.0
            rotor.thrust = 1.0 / self.num_rotors
            if i in (0, 1, 6, 7):  # Outer
                rotor.target_tilt = 90.0
            else:  # Inner
                rotor.target_tilt = 0.0

        # Initialize deterministic random generators
        if self._test_seed is not None:
            self._rotor_randoms = [
                random.Random(self._test_seed + i) for i in range(self.num_rotors)
            ]
        else:
            self._rotor_randoms = [random.Random() for _ in range(self.num_rotors)]

    def _update_telemetry(self) -> None:
        """Update telemetry values based on current mode."""
        if self._telemetry_override:
            return

        if self.current_mode == FlightMode.FIXED_WING:
            target_airspeed = 15.0
            target_altitude = 50.0
        elif self.current_mode == FlightMode.MULTICOPTER:
            target_airspeed = 0.0
            target_altitude = 10.0
        elif self.current_mode == FlightMode.LIFT_AND_CRUISE:
            target_airspeed = 5.0
            target_altitude = 20.0
        else:
            # ASYNC_TILT_TRANSITION (buildup occurs dynamically)
            target_airspeed = self.telemetry.airspeed
            target_altitude = 20.0

        self.telemetry = self.telemetry.model_copy(
            update={"airspeed": target_airspeed, "altitude": target_altitude}
        )

    def _update_tilt_transition(self) -> None:
        """Update rotor tilt angles using the multi-stage state machine."""
        self.transition_steps += 1

        # Check abort condition: failsafe active or timeout (> 150 steps)
        if (
            self.safety_status.failsafe_active or self.transition_steps > 150
        ) and self.transition_state != "ABORT_TO_HOVER":
            self.transition_state = "ABORT_TO_HOVER"
            for rotor in self.rotor_states:
                rotor.target_tilt = 90.0

        # 1. State: INNER_TILT_FORWARD
        if self.transition_state == "INNER_TILT_FORWARD":
            # Outer stays at 90.0, Inner ramps down to 0.0
            for i, rotor in enumerate(self.rotor_states):
                if i in (0, 1, 6, 7):
                    rotor.target_tilt = 90.0
                    rotor.current_tilt = 90.0
                    rotor.tilt = 90.0
                else:
                    rotor.target_tilt = 0.0
                    self._ramp_tilt(i, rotor)

            # Check transition to AIRSPEED_BUILDUP
            if all(self.rotor_states[i].current_tilt <= 0.0 for i in (2, 3, 4, 5)):
                self.transition_state = "AIRSPEED_BUILDUP"

        # 2. State: AIRSPEED_BUILDUP
        elif self.transition_state == "AIRSPEED_BUILDUP":
            # Inner remains at 0.0, Outer remains at 90.0
            for i, rotor in enumerate(self.rotor_states):
                if i in (0, 1, 6, 7):
                    rotor.target_tilt = 90.0
                    rotor.current_tilt = 90.0
                    rotor.tilt = 90.0
                else:
                    rotor.target_tilt = 0.0
                    rotor.current_tilt = 0.0
                    rotor.tilt = 0.0

            # Simulate airspeed buildup
            self._telemetry_override = True
            self.telemetry.airspeed = min(15.0, self.telemetry.airspeed + 2.0)

            # Check transition to OUTER_TILT_FORWARD
            if self.telemetry.airspeed >= 15.0:
                self.transition_state = "OUTER_TILT_FORWARD"
                for i in (0, 1, 6, 7):
                    self.rotor_states[i].target_tilt = 0.0

        # 3. State: OUTER_TILT_FORWARD
        elif self.transition_state == "OUTER_TILT_FORWARD":
            # Inner remains at 0.0, Outer ramps down to 0.0
            for i, rotor in enumerate(self.rotor_states):
                if i in (2, 3, 4, 5):
                    rotor.target_tilt = 0.0
                    rotor.current_tilt = 0.0
                    rotor.tilt = 0.0
                else:
                    rotor.target_tilt = 0.0
                    self._ramp_tilt(i, rotor)

            # Check transition to FIXED_WING_LOCK
            if all(self.rotor_states[i].current_tilt <= 0.0 for i in (0, 1, 6, 7)):
                self.transition_state = "FIXED_WING_LOCK"

        # 4. State: FIXED_WING_LOCK
        elif self.transition_state == "FIXED_WING_LOCK":
            for rotor in self.rotor_states:
                rotor.target_tilt = 0.0
                rotor.current_tilt = 0.0
                rotor.tilt = 0.0
            # Change mode to FIXED_WING
            self._telemetry_override = False
            self.current_mode = FlightMode.FIXED_WING
            self.telemetry = self.telemetry.model_copy(
                update={"current_mode": FlightMode.FIXED_WING}
            )
            self._update_fixed_wing_states()

        # 5. State: ABORT_TO_HOVER
        elif self.transition_state == "ABORT_TO_HOVER":
            for i, rotor in enumerate(self.rotor_states):
                rotor.target_tilt = 90.0
                self._ramp_tilt(i, rotor)

            if all(r.current_tilt >= 90.0 for r in self.rotor_states):
                self._telemetry_override = False
                self.current_mode = FlightMode.MULTICOPTER
                self.telemetry = self.telemetry.model_copy(
                    update={"current_mode": FlightMode.MULTICOPTER}
                )
                self._update_multicopter_states()

    def _ramp_tilt(self, i: int, rotor: RotorState) -> None:
        """Helper to ramp the tilt of a rotor toward its target."""
        diff = rotor.target_tilt - rotor.current_tilt
        if abs(diff) <= self.tilt_transition_complete_threshold:
            rotor.current_tilt = rotor.target_tilt
        else:
            rng = self._rotor_randoms[i]
            speed_variation = 1.0 + (
                rng.uniform(-self._async_speed_variance, self._async_speed_variance)
            )
            speed_variation = max(0.1, speed_variation)
            step = self.tilt_transition_speed * speed_variation * 0.1

            if diff > 0:
                rotor.current_tilt += step
            else:
                rotor.current_tilt -= step

            if (diff > 0 and rotor.current_tilt > rotor.target_tilt) or (
                diff < 0 and rotor.current_tilt < rotor.target_tilt
            ):
                rotor.current_tilt = rotor.target_tilt

        rotor.current_tilt = max(0.0, min(90.0, rotor.current_tilt))
        rotor.tilt = rotor.current_tilt

    def _check_safety(self) -> None:
        """Check safety conditions and update safety status."""
        self.safety_status = self.safety_supervisor.check_safety(
            self.telemetry, self.rotor_states, self.current_mode
        )
        # Control companion output enable (allow_output) based on safety status (Phase 6)
        if self.safety_status.failsafe_active:
            self.allow_output = False
            # Immediately override thrust to safety value (0.0)
            for rotor in self.rotor_states:
                rotor.thrust = 0.0
        else:
            self.allow_output = True

    def _simulation_loop(self) -> None:
        """Simulate telemetry updates and safety monitoring."""
        while self._running:
            with self._lock:
                self._update_telemetry()
                self._check_safety()

                if self.current_mode == FlightMode.ASYNC_TILT_TRANSITION:
                    self._update_tilt_transition()
                    self._check_safety()

            time.sleep(0.05)
