"""
Tests for ThrottleMapper
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.controller.throttle_mapper import ThrottleMapper
from src.rotor.rotor_intent import RotorIntents


def test_throttle_mapper_initialization():
    mapper = ThrottleMapper()
    assert mapper.max_thrust == 10.0
    assert mapper.moment_gain == 1.0
    assert mapper.current_phase == "IDLE"


def test_map_throttle_to_thrust_basic():
    mapper = ThrottleMapper(max_thrust=10.0)
    intents = mapper.map_throttle_to_thrust(0.5)
    
    for i in range(8):
        assert intents.rotors[i].thrust_cmd == 5.0


def test_map_throttle_to_thrust_clamping():
    mapper = ThrottleMapper(max_thrust=10.0)
    
    # Test negative throttle
    intents_neg = mapper.map_throttle_to_thrust(-0.5)
    for i in range(8):
        assert intents_neg.rotors[i].thrust_cmd == 0.0
    
    # Test throttle > 1.0
    intents_high = mapper.map_throttle_to_thrust(1.5)
    for i in range(8):
        assert intents_high.rotors[i].thrust_cmd == 10.0


def test_thrust_phase_tilt():
    mapper = ThrottleMapper()
    mapper.set_phase("THRUST")
    intents = mapper.map_throttle_to_thrust(0.5)
    
    for i in range(8):
        assert intents.rotors[i].tilt_deg == 90.0


def test_non_thrust_phase_tilt():
    mapper = ThrottleMapper()
    mapper.set_phase("IDLE")
    intents = mapper.map_throttle_to_thrust(0.5)
    
    # Phase 14: Inner tilt_deg = 0
    # Outer tilt_deg = 0
    for i in range(8):
        assert intents.rotors[i].tilt_deg == 0.0


def test_roll_intent_outer_only():
    mapper = ThrottleMapper(max_thrust=10.0, moment_gain=1.0)
    mapper.set_phase("IDLE")
    
    intents_input = RotorIntents()
    intents_input.rotors[0].roll_intent = 1.0
    
    intents_output = mapper.map_throttle_to_thrust(0.5, intents_input)
    
    # Outer group should be affected
    # Left Outer (0, 6): thrust -= roll_intent
    # Right Outer (1, 7): thrust += roll_intent
    assert intents_output.rotors[0].thrust_cmd == 5.0 - 1.0
    assert intents_output.rotors[6].thrust_cmd == 5.0 - 1.0
    assert intents_output.rotors[1].thrust_cmd == 5.0 + 1.0
    assert intents_output.rotors[7].thrust_cmd == 5.0 + 1.0
    
    # Inner group should NOT be affected
    for i in [2, 3, 4, 5]:
        assert intents_output.rotors[i].thrust_cmd == 5.0


def test_pitch_intent_outer_only():
    mapper = ThrottleMapper(max_thrust=10.0, moment_gain=1.0)
    mapper.set_phase("IDLE")
    
    intents_input = RotorIntents()
    intents_input.rotors[0].pitch_intent = 1.0
    
    intents_output = mapper.map_throttle_to_thrust(0.5, intents_input)
    
    # Front Outer (0, 1): thrust -= pitch_intent
    # Rear Outer (6, 7): thrust += pitch_intent
    assert intents_output.rotors[0].thrust_cmd == 5.0 - 1.0
    assert intents_output.rotors[1].thrust_cmd == 5.0 - 1.0
    assert intents_output.rotors[6].thrust_cmd == 5.0 + 1.0
    assert intents_output.rotors[7].thrust_cmd == 5.0 + 1.0
    
    # Inner group should NOT be affected
    for i in [2, 3, 4, 5]:
        assert intents_output.rotors[i].thrust_cmd == 5.0


def test_yaw_intent_outer_only():
    mapper = ThrottleMapper(max_thrust=10.0, moment_gain=1.0)
    mapper.set_phase("IDLE")
    
    intents_input = RotorIntents()
    intents_input.rotors[0].yaw_intent = 1.0
    
    intents_output = mapper.map_throttle_to_thrust(0.5, intents_input)
    
    # Left Outer (0, 6): thrust += yaw_intent
    # Right Outer (1, 7): thrust -= yaw_intent
    assert intents_output.rotors[0].thrust_cmd == 5.0 + 1.0
    assert intents_output.rotors[6].thrust_cmd == 5.0 + 1.0
    assert intents_output.rotors[1].thrust_cmd == 5.0 - 1.0
    assert intents_output.rotors[7].thrust_cmd == 5.0 - 1.0
    
    # Inner group should NOT be affected
    for i in [2, 3, 4, 5]:
        assert intents_output.rotors[i].thrust_cmd == 5.0
