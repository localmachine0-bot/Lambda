"""
Tests for airspeed-based mode entry logic.
"""
from src.pixhawk import PixhawkTelemetry


class TestAirspeedEntry:
    def setup_method(self):
        self.telemetry = PixhawkTelemetry()

    def test_forward_flight_requires_airspeed(self):
        """Test that forward flight phases require minimum airspeed."""
        self.telemetry.altitude = 5.0  # Sufficient altitude
        self.telemetry.airspeed = 4.0  # Below minimum
        assert self.telemetry.is_mode_entry_allowed("TRANSITION") is False
        assert self.telemetry.is_mode_entry_allowed("CRUISE") is False
        assert self.telemetry.is_mode_entry_allowed("GLIDE") is False

    def test_non_forward_flight_does_not_require_airspeed(self):
        """Test that non-forward flight phases do not require minimum airspeed."""
        self.telemetry.altitude = 5.0  # Sufficient altitude
        self.telemetry.airspeed = 0.0  # Zero airspeed
        assert self.telemetry.is_mode_entry_allowed("IDLE") is True
        assert self.telemetry.is_mode_entry_allowed("VTOL") is True
