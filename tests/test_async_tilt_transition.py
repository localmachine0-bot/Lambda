import pytest

from backend.domain.models import FlightMode
from backend.domain.pixhawk_bridge import DummyPixhawkBridge


class TestAsyncTiltTransition:
    """Tests for the Asynchronous Tilt Transition Mode."""

    @pytest.fixture
    def bridge(self) -> DummyPixhawkBridge:
        """Create a DummyPixhawkBridge instance for testing."""
        return DummyPixhawkBridge(num_rotors=8)

    def test_async_tilt_transition_starts(self, bridge: DummyPixhawkBridge) -> None:
        """Test that switching to ASYNC_TILT_TRANSITION mode sets correct initial targets."""
        # Start in MULTICOPTER mode (all tilts = 90.0)
        assert bridge.set_mode(FlightMode.MULTICOPTER)
        telemetry = bridge.get_telemetry()
        assert telemetry.current_mode == FlightMode.MULTICOPTER

        # Switch to ASYNC_TILT_TRANSITION mode
        assert bridge.set_mode(FlightMode.ASYNC_TILT_TRANSITION)
        telemetry = bridge.get_telemetry()
        assert telemetry.current_mode == FlightMode.ASYNC_TILT_TRANSITION
        assert bridge.transition_state == "INNER_TILT_FORWARD"

        # Check target tilts: outer stays at 90, inner goes to 0
        for rotor in telemetry.rotor_states:
            if rotor.rotor_id in (0, 1, 6, 7):
                assert rotor.target_tilt == 90.0
                assert rotor.current_tilt == 90.0
            else:
                assert rotor.target_tilt == 0.0
                assert rotor.current_tilt == 90.0

    def test_async_tilt_transition_progress(self, bridge: DummyPixhawkBridge) -> None:
        """Test that tilt angles progress through all stages: Inner Tilt -> Airspeed Buildup -> Outer Tilt -> Fixed-Wing."""
        bridge._test_seed = 42

        # 1. Start in MULTICOPTER
        assert bridge.set_mode(FlightMode.MULTICOPTER)

        # 2. Switch to ASYNC_TILT_TRANSITION
        assert bridge.set_mode(FlightMode.ASYNC_TILT_TRANSITION)
        assert bridge.transition_state == "INNER_TILT_FORWARD"

        # Step until INNER_TILT_FORWARD completes
        # Inner tilts ramp down from 90 to 0. Outer stays at 90.
        for _ in range(50):
            bridge.step()
            if bridge.transition_state != "INNER_TILT_FORWARD":
                break

        assert bridge.transition_state == "AIRSPEED_BUILDUP"
        telemetry = bridge.get_telemetry()
        for r in telemetry.rotor_states:
            if r.rotor_id in (2, 3, 4, 5):
                assert r.current_tilt == 0.0
            else:
                assert r.current_tilt == 90.0

        # Step until AIRSPEED_BUILDUP completes (airspeed builds to 15.0)
        for _ in range(20):
            bridge.step()
            if bridge.transition_state != "AIRSPEED_BUILDUP":
                break

        assert bridge.transition_state == "OUTER_TILT_FORWARD"
        assert bridge.telemetry.airspeed >= 15.0

        # Step until OUTER_TILT_FORWARD completes (outer tilts ramp to 0)
        # and it locks into FIXED_WING mode.
        for _ in range(50):
            bridge.step()
            if bridge.current_mode == FlightMode.FIXED_WING:
                break

        assert bridge.current_mode == FlightMode.FIXED_WING
        telemetry = bridge.get_telemetry()
        for r in telemetry.rotor_states:
            assert r.current_tilt == 0.0
            assert r.tilt == 0.0

    def test_async_tilt_transition_safety(self, bridge: DummyPixhawkBridge) -> None:
        """Test that safety checks do not block ASYNC_TILT_TRANSITION mode."""
        bridge._test_seed = 42
        assert bridge.set_mode(FlightMode.MULTICOPTER)
        assert bridge.set_mode(FlightMode.ASYNC_TILT_TRANSITION)

        safety_status = bridge.get_safety_status()
        assert not safety_status.failsafe_active, "Failsafe should not be active during transition"
        assert not safety_status.tilt_mismatch_detected, "Tilt mismatch should not be detected during transition"

    def test_async_tilt_transition_abort(self, bridge: DummyPixhawkBridge) -> None:
        """Test that transition aborts back to MULTICOPTER if failsafe triggers."""
        bridge._test_seed = 42
        assert bridge.set_mode(FlightMode.MULTICOPTER)
        assert bridge.set_mode(FlightMode.ASYNC_TILT_TRANSITION)

        # Trigger altitude limit failure
        bridge._telemetry_override = True
        bridge.telemetry = bridge.telemetry.model_copy(update={"altitude": 150.0})

        # Step once to run safety and trigger abort
        bridge.step()
        assert bridge.transition_state == "ABORT_TO_HOVER"

        # Step until it transitions back to MULTICOPTER
        for _ in range(50):
            bridge.step()
            if bridge.current_mode == FlightMode.MULTICOPTER:
                break

        assert bridge.current_mode == FlightMode.MULTICOPTER
        telemetry = bridge.get_telemetry()
        for r in telemetry.rotor_states:
            assert r.current_tilt == 90.0

    def test_async_tilt_transition_timeout(self, bridge: DummyPixhawkBridge) -> None:
        """Test that transition timeout (transition_steps > 150) triggers ABORT_TO_HOVER."""
        bridge._test_seed = 42
        assert bridge.set_mode(FlightMode.MULTICOPTER)
        assert bridge.set_mode(FlightMode.ASYNC_TILT_TRANSITION)

        # Manually set transition_steps to 150 to trigger timeout on next step
        bridge.transition_steps = 150

        # Step once to trigger timeout check
        bridge.step()
        assert bridge.transition_state == "ABORT_TO_HOVER"

        # Step until it transitions back to MULTICOPTER
        for _ in range(50):
            bridge.step()
            if bridge.current_mode == FlightMode.MULTICOPTER:
                break

        assert bridge.current_mode == FlightMode.MULTICOPTER
        telemetry = bridge.get_telemetry()
        for r in telemetry.rotor_states:
            assert r.current_tilt == 90.0

    def test_async_tilt_transition_resets_telemetry_override(self, bridge: DummyPixhawkBridge) -> None:
        """Test that transition to FIXED_WING mode correctly resets the _telemetry_override flag."""
        bridge._test_seed = 42
        assert bridge.set_mode(FlightMode.MULTICOPTER)
        assert bridge.set_mode(FlightMode.ASYNC_TILT_TRANSITION)

        # Manually set _telemetry_override to True to simulate a previous override
        bridge._telemetry_override = True

        # Step through the transition to FIXED_WING
        for _ in range(100):
            bridge.step()
            if bridge.current_mode == FlightMode.FIXED_WING:
                break

        assert bridge.current_mode == FlightMode.FIXED_WING
        # Verify that _telemetry_override is reset to False
        assert bridge._telemetry_override is False, "_telemetry_override should be reset after transition to FIXED_WING"

    def test_async_tilt_transition_boundary_safety_abort(self, bridge: DummyPixhawkBridge) -> None:
        """Test that safety violation at boundary of state transition triggers abort."""
        bridge._test_seed = 42
        assert bridge.set_mode(FlightMode.MULTICOPTER)
        assert bridge.set_mode(FlightMode.ASYNC_TILT_TRANSITION)

        # Step until AIRSPEED_BUILDUP state
        for _ in range(50):
            bridge.step()
            if bridge.transition_state == "AIRSPEED_BUILDUP":
                break

        # Trigger altitude limit failure during AIRSPEED_BUILDUP
        bridge._telemetry_override = True
        bridge.telemetry = bridge.telemetry.model_copy(update={"altitude": 150.0})

        # Step once to run safety and trigger abort
        bridge.step()
        assert bridge.transition_state == "ABORT_TO_HOVER"

        # Step until it transitions back to MULTICOPTER
        for _ in range(50):
            bridge.step()
            if bridge.current_mode == FlightMode.MULTICOPTER:
                break

        assert bridge.current_mode == FlightMode.MULTICOPTER
        telemetry = bridge.get_telemetry()
        for r in telemetry.rotor_states:
            assert r.current_tilt == 90.0
