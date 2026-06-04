"""
Tests for PixhawkTelemetry and PixhawkCommand.
"""
import sys
import os

# Ensure src is in path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.pixhawk import PixhawkTelemetry, PixhawkCommand, Safety


class TestPixhawkTelemetry:
    def test_initial_state(self):
        telemetry = PixhawkTelemetry()
        assert telemetry.failsafe is False
        assert telemetry.tilt_mismatch is False
        assert telemetry.airspeed == 0.0
        assert telemetry.altitude == 0.0
        assert telemetry.safety == Safety.NORMAL

    def test_failsafe_sets_critical(self):
        telemetry = PixhawkTelemetry()
        telemetry.failsafe = True
        assert telemetry.safety == Safety.CRITICAL

    def test_tilt_mismatch_sets_critical(self):
        telemetry = PixhawkTelemetry()
        telemetry.tilt_mismatch = True
        assert telemetry.safety == Safety.CRITICAL

    def test_is_mode_entry_allowed_normal(self):
        telemetry = PixhawkTelemetry()
        telemetry.altitude = 5.0
        telemetry.airspeed = 10.0
        assert telemetry.is_mode_entry_allowed("TRANSITION") is True

    def test_is_mode_entry_allowed_failsafe(self):
        telemetry = PixhawkTelemetry()
        telemetry.failsafe = True
        assert telemetry.is_mode_entry_allowed("TRANSITION") is False

    def test_is_mode_entry_allowed_tilt_mismatch(self):
        telemetry = PixhawkTelemetry()
        telemetry.tilt_mismatch = True
        assert telemetry.is_mode_entry_allowed("TRANSITION") is False

    def test_is_mode_entry_allowed_low_airspeed(self):
        telemetry = PixhawkTelemetry()
        telemetry.altitude = 5.0
        telemetry.airspeed = 2.0
        assert telemetry.is_mode_entry_allowed("TRANSITION") is False
        # VTOL phase should still be allowed if altitude is sufficient
        assert telemetry.is_mode_entry_allowed("VTOL") is True

    def test_is_mode_entry_allowed_low_altitude(self):
        telemetry = PixhawkTelemetry()
        telemetry.altitude = 1.0
        telemetry.airspeed = 10.0
        # Should reject entry regardless of phase due to low altitude
        assert telemetry.is_mode_entry_allowed("VTOL") is False
        assert telemetry.is_mode_entry_allowed("TRANSITION") is False

    def test_is_mode_entry_allowed_at_minimum_altitude(self):
        telemetry = PixhawkTelemetry()
        telemetry.altitude = 2.0  # MIN_ALTITUDE
        telemetry.airspeed = 10.0
        assert telemetry.is_mode_entry_allowed("VTOL") is True

    def test_is_mode_entry_allowed_above_minimum_altitude(self):
        telemetry = PixhawkTelemetry()
        telemetry.altitude = 2.1
        telemetry.airspeed = 10.0
        assert telemetry.is_mode_entry_allowed("VTOL") is True


class TestPixhawkCommand:
    def test_allow_output_normal(self):
        cmd = PixhawkCommand(safety=Safety.NORMAL)
        assert cmd.allow_output is True

    def test_allow_output_caution(self):
        cmd = PixhawkCommand(safety=Safety.CAUTION)
        assert cmd.allow_output is True

    def test_allow_output_warning(self):
        cmd = PixhawkCommand(safety=Safety.WARNING)
        assert cmd.allow_output is False

    def test_allow_output_critical(self):
        cmd = PixhawkCommand(safety=Safety.CRITICAL)
        assert cmd.allow_output is False