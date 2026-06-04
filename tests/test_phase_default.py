"""
Tests for default phase behavior.
"""
from src.controller.throttle_mapper import ThrottleMapper
from src.core import ActorCriticAgent


def test_throttle_mapper_default_phase():
    """Verify that ThrottleMapper defaults to IDLE phase."""
    mapper = ThrottleMapper()
    assert mapper.current_phase == "IDLE"


def test_actor_critic_agent_default_phase():
    """Verify that ActorCriticAgent defaults to IDLE phase."""
    agent = ActorCriticAgent()
    assert agent.current_phase == "IDLE"
    assert agent.throttle_mapper.current_phase == "IDLE"
