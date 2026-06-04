"""
Tests for Pixhawk failsafe mode entry rejection.
"""
from src.pixhawk import PixhawkTelemetry, Safety


class TestPixhawkTelemetry:
    """Test suite for PixhawkTelemetry class."""

    def setup_method(self):
        """Set up test fixtures."""
        self.telemetry = PixhawkTelemetry()

    def test_failsafe_active_rejects_mode_entry(self):
        """Test that mode entry is rejected when failsafe is active."""
        self.telemetry.failsafe = True
        assert self.telemetry.failsafe_active is True
        assert self.telemetry.is_mode_entry_allowed("TRANSITION") is False
        assert self.telemetry.is_mode_entry_allowed("CRUISE") is False
        assert self.telemetry.is_mode_entry_allowed("IDLE") is False

    def test_failsafe_inactive_allows_mode_entry(self):
        """Test that mode entry is allowed when failsafe is inactive."""
        self.telemetry.failsafe = False
        assert self.telemetry.failsafe_active is False
        # Ensure other conditions are met for entry
        self.telemetry.airspeed = 10.0
        self.telemetry.altitude = 5.0
        self.telemetry.tilt_mismatch = False
        assert self.telemetry.is_mode_entry_allowed("TRANSITION") is True
        assert self.telemetry.is_mode_entry_allowed("CRUISE") is True

    def test_tilt_mismatch_rejects_mode_entry(self):
        """Test that mode entry is rejected when tilt mismatch is detected."""
        self.telemetry.tilt_mismatch = True
        assert self.telemetry.is_mode_entry_allowed("TRANSITION") is False

    def test_insufficient_altitude_rejects_mode_entry(self):
        """Test that mode entry is rejected when altitude is insufficient."""
        self.telemetry.altitude = 1.0  # Below MIN_ALTITUDE
        assert self.telemetry.is_mode_entry_allowed("TRANSITION") is False

    def test_insufficient_airspeed_rejects_forward_flight(self):
        """Test that forward flight phases are rejected if airspeed is insufficient."""
        self.telemetry.airspeed = 2.0  # Below MIN_AIRSPEED_FOR_FORWARD_FLIGHT
        self.telemetry.altitude = 5.0
        assert self.telemetry.is_mode_entry_allowed("TRANSITION") is False
        assert self.telemetry.is_mode_entry_allowed("CRUISE") is False
        assert self.telemetry.is_mode_entry_allowed("GLIDE") is False

    def test_sufficient_airspeed_allows_forward_flight(self):
        """Test that forward flight phases are allowed if airspeed is sufficient."""
        self.telemetry.airspeed = 10.0
        self.telemetry.altitude = 5.0
        assert self.telemetry.is_mode_entry_allowed("TRANSITION") is True
        assert self.telemetry.is_mode_entry_allowed("CRUISE") is True
        assert self.telemetry.is_mode_entry_allowed("GLIDE") is True

    def test_safety_status_on_failsafe(self):
        """Test that safety status is CRITICAL when failsafe is active."""
        self.telemetry.failsafe = True
        assert self.telemetry.safety == Safety.CRITICAL

    def test_safety_status_on_tilt_mismatch(self):
        """Test that safety status is CRITICAL when tilt mismatch is detected."""
        self.telemetry.tilt_mismatch = True
        assert self.telemetry.safety == Safety.CRITICAL

    def test_safety_status_normal(self):
        """Test that safety status is NORMAL when no issues."""
        self.telemetry.failsafe = False
        self.telemetry.tilt_mismatch = False
        assert self.telemetry.safety == Safety.NORMAL
