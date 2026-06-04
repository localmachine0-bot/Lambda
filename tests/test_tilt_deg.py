"""
Tests for tilt_deg behavior across phases
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.controller.throttle_mapper import ThrottleMapper


def test_tilt_deg_thrust_phase():
    """In THRUST phase, all rotors should have tilt_deg = 90.0."""
    mapper = ThrottleMapper()
    mapper.set_phase("THRUST")
    intents = mapper.map_throttle_to_thrust(0.5)
    
    for i in range(8):
        assert intents.rotors[i].tilt_deg == 90.0


def test_tilt_deg_idle_phase():
    """In IDLE phase, all rotors should have tilt_deg = 0.0 (Phase 14)."""
    mapper = ThrottleMapper()
    mapper.set_phase("IDLE")
    intents = mapper.map_throttle_to_thrust(0.5)
    
    for i in range(8):
        assert intents.rotors[i].tilt_deg == 0.0


def test_tilt_deg_transition_phase():
    """In TRANSITION phase, all rotors should have tilt_deg = 0.0 (Phase 14)."""
    mapper = ThrottleMapper()
    mapper.set_phase("TRANSITION")
    intents = mapper.map_throttle_to_thrust(0.5)
    
    for i in range(8):
        assert intents.rotors[i].tilt_deg == 0.0
