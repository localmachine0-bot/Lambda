"""
Tests for PixhawkTelemetry class.
"""
from src.pixhawk import PixhawkTelemetry, Safety


class TestPixhawkTelemetry:
    def setup_method(self):
        self.telemetry = PixhawkTelemetry()

    def test_initial_state(self):
        """Test initial state of telemetry."""
        assert self.telemetry.failsafe is False
        assert self.telemetry.tilt_mismatch is False
        assert self.telemetry.safety == Safety.NORMAL
        assert self.telemetry.airspeed == 0.0
        assert self.telemetry.altitude == 0.0

    def test_failsafe_sets_critical_safety(self):
        """Test that setting failsafe updates safety to CRITICAL."""
        self.telemetry.failsafe = True
        assert self.telemetry.safety == Safety.CRITICAL

    def test_tilt_mismatch_sets_critical_safety(self):
        """Test that setting tilt_mismatch updates safety to CRITICAL."""
        self.telemetry.tilt_mismatch = True
        assert self.telemetry.safety == Safety.CRITICAL

    def test_is_mode_entry_allowed_normal(self):
        """Test that mode entry is allowed under normal conditions with sufficient altitude."""
        # Set valid altitude to pass the global check
        self.telemetry.altitude = 5.0
        assert self.telemetry.is_mode_entry_allowed("IDLE") is True

    def test_is_mode_entry_allowed_rejected_due_to_failsafe(self):
        """Test that mode entry is rejected if failsafe is active."""
        self.telemetry.failsafe = True
        self.telemetry.altitude = 5.0  # Ensure altitude is not the blocker
        assert self.telemetry.is_mode_entry_allowed("IDLE") is False

    def test_is_mode_entry_allowed_rejected_due_to_tilt_mismatch(self):
        """Test that mode entry is rejected if tilt mismatch is detected."""
        self.telemetry.tilt_mismatch = True
        self.telemetry.altitude = 5.0  # Ensure altitude is not the blocker
        assert self.telemetry.is_mode_entry_allowed("IDLE") is False

    def test_is_mode_entry_allowed_rejected_due_to_low_altitude(self):
        """Test that mode entry is rejected if altitude is insufficient."""
        self.telemetry.altitude = 1.0  # Below MIN_ALTITUDE (2.0)
        assert self.telemetry.is_mode_entry_allowed("IDLE") is False

    def test_is_mode_entry_allowed_rejected_due_to_low_altitude_forward_flight(self):
        """Test that mode entry is rejected if altitude is insufficient for forward flight."""
        self.telemetry.altitude = 1.0  # Below MIN_ALTITUDE (2.0)
        assert self.telemetry.is_mode_entry_allowed("TRANSITION") is False

    def test_is_mode_entry_allowed_rejected_due_to_low_airspeed_forward_flight(self):
        """Test that mode entry is rejected if airspeed is insufficient for forward flight."""
        self.telemetry.altitude = 5.0  # Sufficient altitude
        self.telemetry.airspeed = 3.0  # Below MIN_AIRSPEED_FOR_FORWARD_FLIGHT (5.0)
        assert self.telemetry.is_mode_entry_allowed("TRANSITION") is False

    def test_is_mode_entry_allowed_allowed_with_sufficient_airspeed_forward_flight(self):
        """Test that mode entry is allowed if airspeed is sufficient for forward flight."""
        self.telemetry.altitude = 5.0  # Sufficient altitude
        self.telemetry.airspeed = 10.0  # Above MIN_AIRSPEED_FOR_FORWARD_FLIGHT (5.0)
        assert self.telemetry.is_mode_entry_allowed("TRANSITION") is True

    def test_is_mode_entry_allowed_allowed_with_sufficient_altitude_idle(self):
        """Test that mode entry is allowed for IDLE phase with sufficient altitude."""
        self.telemetry.altitude = 5.0  # Sufficient altitude
        assert self.telemetry.is_mode_entry_allowed("IDLE") is True
