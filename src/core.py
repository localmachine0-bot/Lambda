"""
Core Module

Core utilities and main application logic.
"""

import sys
import os
from typing import Optional

# Ensure src is in path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import torch
import torch.nn as nn
import torch.optim as optim

from src.rotor.rotor_intent import RotorIntents
from src.controller.throttle_mapper import ThrottleMapper
from src.pixhawk import PixhawkTelemetry


class ActorCriticNetwork(nn.Module):
    """
    Neural network for Actor-Critic reinforcement learning.
    Uses a shared feature extractor with separate actor and critic heads.
    """
    def __init__(self, state_dim: int, action_dim: int, hidden_dim: int = 64):
        super(ActorCriticNetwork, self).__init__()
        
        self.shared_layers = nn.Sequential(
            nn.Linear(state_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, hidden_dim),
            nn.ReLU()
        )
        
        # Actor head: outputs action parameters (e.g., mean of Gaussian distribution)
        self.actor_head = nn.Linear(hidden_dim, action_dim)
        
        # Critic head: outputs state value
        self.critic_head = nn.Linear(hidden_dim, 1)

    def forward(self, state):
        """
        Forward pass through the network.
        
        Args:
            state: Input state tensor.
            
        Returns:
            action_mean: Mean of the action distribution.
            state_value: Estimated state value.
        """
        features = self.shared_layers(state)
        action_mean = self.actor_head(features)
        state_value = self.critic_head(features)
        return action_mean, state_value


class ActorCritic:
    """
    Actor-Critic reinforcement learning component using PyTorch.
    """
    def __init__(self, state_dim: int, action_dim: int, learning_rate: float = 0.001, discount_factor: float = 0.99):
        self.device = torch.device("cpu")
        self.network = ActorCriticNetwork(state_dim, action_dim).to(self.device)
        self.optimizer = optim.Adam(self.network.parameters(), lr=learning_rate)
        self.discount_factor = discount_factor
        self.state_dim = state_dim
        self.action_dim = action_dim

    def get_action(self, state_tensor: torch.Tensor) -> torch.Tensor:
        """
        Get action from the actor network.
        
        Args:
            state_tensor: Input state tensor.
            
        Returns:
            Action tensor.
        """
        self.network.eval()
        with torch.no_grad():
            action_mean, _ = self.network(state_tensor)
        return action_mean

    def update(self, state: torch.Tensor, action: torch.Tensor, reward: float, next_state: torch.Tensor, done: bool):
        """
        Update the network parameters using TD learning.
        
        Args:
            state: Current state tensor.
            action: Action taken tensor.
            reward: Reward received.
            next_state: Next state tensor.
            done: Whether the episode is done.
        """
        self.network.train()
        
        # Get current value estimates
        _, current_value = self.network(state)
        _, next_value = self.network(next_state)
        
        # Calculate TD target
        td_target = reward + self.discount_factor * next_value * (1 - done)
        
        # Calculate loss (MSE between current value and TD target)
        loss = nn.MSELoss()(current_value, td_target.detach())
        
        # Update network
        self.optimizer.zero_grad()
        loss.backward()
        self.optimizer.step()

    def get_value(self, state: torch.Tensor) -> float:
        """
        Get the value of a state.
        
        Args:
            state: Input state tensor.
            
        Returns:
            State value.
        """
        self.network.eval()
        with torch.no_grad():
            _, value = self.network(state)
        return value.item()


class ActorCriticAgent:
    """
    Agent that uses Actor-Critic architecture for control.
    Integrates with ThrottleMapper for low-level control.
    """
    def __init__(self, state_dim: int = 8, action_dim: int = 1, learning_rate: float = 0.001, discount_factor: float = 0.99):
        self.actor_critic = ActorCritic(state_dim, action_dim, learning_rate, discount_factor)
        self.throttle_mapper = ThrottleMapper()
        self.pixhawk_telemetry = PixhawkTelemetry()
        self.current_phase = "IDLE"
        self.state_dim = state_dim

    def set_phase(self, phase: str) -> bool:
        """
        Set the current flight phase.
        
        Args:
            phase: The flight phase (e.g., 'THRUST', 'IDLE', 'TRANSITION').
            
        Returns:
            bool: True if phase was changed successfully, False if blocked by telemetry.
        """
        if not self.pixhawk_telemetry.is_mode_entry_allowed(target_phase=phase):
            return False
        
        self.current_phase = phase
        self.throttle_mapper.set_phase(phase)
        return True

    def act(self, state: list, throttle_override: Optional[float] = None, intents: Optional[RotorIntents] = None) -> RotorIntents:
        """
        Perform an action based on the current state.
        
        Args:
            state: Current state as a list of values.
            throttle_override: Optional throttle value to override network output.
            intents: Current rotor intents.
            
        Returns:
            New rotor intents.
        """
        # Convert state to tensor
        state_tensor = torch.tensor(state, dtype=torch.float32).unsqueeze(0)
        
        # Get action from actor network
        action_mean = self.actor_critic.get_action(state_tensor)
        
        # Extract throttle from action (assuming first action dimension is throttle)
        if throttle_override is not None:
            throttle = throttle_override
        else:
            throttle = action_mean[0].item()
        
        # Clamp throttle to valid range
        throttle = max(0.0, min(1.0, throttle))
        
        # Map throttle to thrust using ThrottleMapper
        return self.throttle_mapper.map_throttle_to_thrust(throttle, intents)

    def learn(self, state: list, action: RotorIntents, reward: float, next_state: list, done: bool):
        """
        Learn from experience.
        
        Args:
            state: Previous state as a list.
            action: Action taken (RotorIntents).
            reward: Reward received.
            next_state: Next state as a list.
            done: Whether the episode is done.
        """
        state_tensor = torch.tensor(state, dtype=torch.float32).unsqueeze(0)
        next_state_tensor = torch.tensor(next_state, dtype=torch.float32).unsqueeze(0)
        
        # Create action tensor (example: using throttle from action)
        # This is a simplified action representation for learning
        action_tensor = torch.tensor([action.rotors[0].thrust_cmd], dtype=torch.float32).unsqueeze(0)
        
        self.actor_critic.update(state_tensor, action_tensor, reward, next_state_tensor, done)


def main():
    """Main entry point."""
    print("Lambda 8-Rotor Tandem-Wing Controller Initialized.")
    
    # Example usage
    agent = ActorCriticAgent()
    
    # Test THRUST phase
    agent.set_phase("THRUST")
    intents = RotorIntents()
    result = agent.act([0.0] * 8, throttle_override=0.5, intents=intents)
    
    # Verify tilt_deg: In THRUST phase, all rotors should be 90.0 (vertical)
    for i in range(8):
        assert result.rotors[i].tilt_deg == 90.0, f"Rotor {i} tilt_deg is {result.rotors[i].tilt_deg}, expected 90.0"
    
    print("THRUST phase: All rotors have tilt_deg = 90.0")
    
    # Test non-THRUST phase (e.g., IDLE or default)
    agent.set_phase("IDLE")
    result_idle = agent.act([0.0] * 8, throttle_override=0.5, intents=intents)
    
    # Verify tilt_deg: Outer (0,1,6,7) = 0.0, Inner (2,3,4,5) = 0.0 (Phase 14)
    outer_indices = [0, 1, 6, 7]
    inner_indices = [2, 3, 4, 5]
    
    for i in outer_indices:
        assert result_idle.rotors[i].tilt_deg == 0.0, f"Rotor {i} tilt_deg is {result_idle.rotors[i].tilt_deg}, expected 0.0"
    
    for i in inner_indices:
        assert result_idle.rotors[i].tilt_deg == 0.0, f"Rotor {i} tilt_deg is {result_idle.rotors[i].tilt_deg}, expected 0.0"
    
    print("IDLE phase: Outer rotors have tilt_deg = 0.0, Inner rotors have tilt_deg = 0.0")

if __name__ == "__main__":
    main()
