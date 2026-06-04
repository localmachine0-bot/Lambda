"""
Controller Module

Main entry point for control logic.
"""

from src.controller.throttle_mapper import ThrottleMapper

def create_controller(max_thrust=10.0, moment_gain=1.0):
    """Factory function to create a ThrottleMapper instance."""
    return ThrottleMapper(max_thrust=max_thrust, moment_gain=moment_gain)
