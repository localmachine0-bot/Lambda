"""
Specific tests for altitude-based entry rejection.
"""
import sys
import os

# Ensure src is in path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.pixhawk import PixhawkTelemetry


class TestAltitudeEntryRejection:
    def test_reject_entry_when_altitude_below_minimum(self):
        telemetry = PixhawkTelemetry()
        telemetry.altitude = 1.5  # Below MIN_ALTITUDE (2.0)
        assert telemetry.is_mode_entry_allowed("VTOL") is False
        assert telemetry.is_mode_entry_allowed("TRANSITION") is False

    def test_allow_entry_when_altitude_at_minimum(self):
        telemetry = PixhawkTelemetry()
        telemetry.altitude = 2.0  # At MIN_ALTITUDE
        assert telemetry.is_mode_entry_allowed("VTOL") is True

    def test_allow_entry_when_altitude_above_minimum(self):
        telemetry = PixhawkTelemetry()
        telemetry.altitude = 10.0  # Above MIN_ALTITUDE
        assert telemetry.is_mode_entry_allowed("VTOL") is True

    def test_altitude_check_takes_precedence_over_airspeed(self):
        telemetry = PixhawkTelemetry()
        telemetry.altitude = 1.0  # Low altitude
        telemetry.airspeed = 20.0  # High airspeed
        # Should still reject due to low altitude
        assert telemetry.is_mode_entry_allowed("TRANSITION") is False