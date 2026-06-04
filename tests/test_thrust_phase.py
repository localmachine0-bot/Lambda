"""
Tests for THRUST phase behavior
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.controller.throttle_mapper import ThrottleMapper
from src.rotor.rotor_intent import RotorIntents


def test_thrust_phase_all_rotors_vertical():
    """In THRUST phase, all rotors should be vertical (90 degrees)."""
    mapper = ThrottleMapper()
    mapper.set_phase("THRUST")
    intents = mapper.map_throttle_to_thrust(0.5)
    
    for i in range(8):
        assert intents.rotors[i].tilt_deg == 90.0, f"Rotor {i} tilt_deg is {intents.rotors[i].tilt_deg}, expected 90.0"


def test_thrust_phase_thrust_distribution():
    """In THRUST phase, thrust should be distributed uniformly."""
    mapper = ThrottleMapper(max_thrust=10.0)
    mapper.set_phase("THRUST")
    intents = mapper.map_throttle_to_thrust(0.5)
    
    for i in range(8):
        assert intents.rotors[i].thrust_cmd == 5.0


def test_thrust_phase_ignores_intents():
    """In THRUST phase, attitude intents should be ignored."""
    mapper = ThrottleMapper(max_thrust=10.0, moment_gain=1.0)
    mapper.set_phase("THRUST")
    
    intents_input = RotorIntents()
    intents_input.rotors[0].roll_intent = 10.0
    intents_input.rotors[0].pitch_intent = 10.0
    intents_input.rotors[0].yaw_intent = 10.0
    
    intents_output = mapper.map_throttle_to_thrust(0.5, intents_input)
    
    # All rotors should have the same thrust (uniform distribution)
    for i in range(8):
        assert intents_output.rotors[i].thrust_cmd == 5.0
