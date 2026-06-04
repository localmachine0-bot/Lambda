"""
Tests for restored logic
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.controller.throttle_mapper import ThrottleMapper


def test_restored_throttle_mapping():
    """Test that throttle mapping works correctly."""
    mapper = ThrottleMapper(max_thrust=10.0)
    intents = mapper.map_throttle_to_thrust(0.5)
    
    for i in range(8):
        assert intents.rotors[i].thrust_cmd == 5.0


def test_restored_phase_handling():
    """Test that phase handling works correctly."""
    mapper = ThrottleMapper()
    
    # Test THRUST phase
    mapper.set_phase("THRUST")
    intents_thrust = mapper.map_throttle_to_thrust(0.5)
    for i in range(8):
        assert intents_thrust.rotors[i].tilt_deg == 90.0
    
    # Test IDLE phase
    mapper.set_phase("IDLE")
    intents_idle = mapper.map_throttle_to_thrust(0.5)
    for i in range(8):
        assert intents_idle.rotors[i].tilt_deg == 0.0
