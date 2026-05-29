import torch
import torch.nn as nn
import torch.optim as optim
import numpy as np


class ActorCriticNetwork(nn.Module):
    """Combined actor-critic neural network."""
    
    def __init__(self, state_dim, action_dim, hidden_dim=64):
        super(ActorCriticNetwork, self).__init__()
        self.state_dim = state_dim
        self.action_dim = action_dim
        
        # Shared layers
        self.shared = nn.Sequential(
            nn.Linear(state_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, hidden_dim),
            nn.ReLU()
        )
        
        # Actor head - outputs action probabilities
        self.actor = nn.Linear(hidden_dim, action_dim)
        
        # Critic head - outputs state value
        self.critic = nn.Linear(hidden_dim, 1)
    
    def forward(self, state):
        """Forward pass through the network.
        
        Args:
            state: Input state tensor
            
        Returns:
            action_probs: Action probabilities from softmax
            state_value: Estimated state value
        """
        shared_features = self.shared(state)
        action_logits = self.actor(shared_features)
        action_probs = torch.softmax(action_logits, dim=-1)
        state_value = self.critic(shared_features)
        
        return action_probs, state_value


class ActorCriticAgent:
    """Actor-Critic reinforcement learning agent."""
    
    def __init__(self, state_dim, action_dim, learning_rate=0.001, gamma=0.99, 
                 entropy_coef=0.01, value_coef=0.5):
        """Initialize the actor-critic agent.
        
        Args:
            state_dim: Dimension of the state space
            action_dim: Dimension of the action space
            learning_rate: Learning rate for optimizer
            gamma: Discount factor for future rewards
            entropy_coef: Coefficient for entropy regularization
            value_coef: Coefficient for value loss
        """
        self.state_dim = state_dim
        self.action_dim = action_dim
        self.gamma = gamma
        self.entropy_coef = entropy_coef
        self.value_coef = value_coef
        
        # Initialize network and optimizer
        self.network = ActorCriticNetwork(state_dim, action_dim)
        self.optimizer = optim.Adam(self.network.parameters(), lr=learning_rate)
        
        # Storage for training
        self.states = []
        self.actions = []
        self.rewards = []
        self.log_probs = []
        self.values = []
    
    def _process_state(self, state):
        if isinstance(state, torch.Tensor) and state.dim() == 0:
            state = state.item()
        if isinstance(state, (int, np.integer)):
            one_hot = np.zeros(self.state_dim, dtype=np.float32)
            one_hot[state] = 1.0
            state = torch.FloatTensor(one_hot)
        elif isinstance(state, np.ndarray):
            state = torch.FloatTensor(state)
        
        if state.dim() == 1:
            state = state.unsqueeze(0)
        return state

    def select_action(self, state):
        """Select an action based on the current policy.
        
        Args:
            state: Current state (numpy array or tensor)
            
        Returns:
            action: Selected action index
        """
        state = self._process_state(state)
        
        # Get action probabilities and state value
        action_probs, state_value = self.network(state)
        
        # Sample action from the probability distribution
        action_dist = torch.distributions.Categorical(action_probs)
        action = action_dist.sample()
        
        # Store for training
        log_prob = action_dist.log_prob(action)
        self.actions.append(action.item())
        self.log_probs.append(log_prob)
        self.values.append(state_value.squeeze().item())
        
        return action.item()
    
    def store_transition(self, state, reward):
        """Store a transition for later training.
        
        Args:
            state: Current state
            reward: Reward received
        """
        state = self._process_state(state)
        
        self.states.append(state)
        self.rewards.append(reward)
    
    def compute_returns(self, last_value=0.0):
        """Compute discounted returns for each timestep.
        
        Args:
            last_value: Value of the final state (usually 0)
            
        Returns:
            returns: List of discounted returns
        """
        returns = []
        discounted_sum = last_value
        
        for reward in reversed(self.rewards):
            discounted_sum = reward + self.gamma * discounted_sum
            returns.insert(0, discounted_sum)
        
        return returns
    
    def train(self, last_value=0.0):
        """Perform a training step using stored transitions.
        
        Args:
            last_value: Value of the final state
            
        Returns:
            loss: Total loss value
        """
        if len(self.rewards) == 0:
            return 0.0
        
        # Compute returns
        returns = self.compute_returns(last_value)
        returns = torch.FloatTensor(returns)
        
        # Normalize returns
        if len(returns) > 1:
            returns = (returns - returns.mean()) / (returns.std() + 1e-8)
        
        # Convert stored data to tensors
        states = torch.stack(self.states)
        _ = torch.LongTensor(self.actions)
        log_probs = torch.stack(self.log_probs)
        values = torch.FloatTensor(self.values).unsqueeze(1)
        
        # Compute advantages
        advantages = returns - values.detach()
        
        # Actor loss (policy gradient)
        actor_loss = -(log_probs * advantages.detach()).mean()
        
        # Critic loss (value function)
        critic_loss = nn.MSELoss()(values, returns)
        
        # Entropy bonus for exploration
        action_probs, _ = self.network(states)
        action_dist = torch.distributions.Categorical(action_probs)
        entropy = action_dist.entropy().mean()
        
        # Total loss
        loss = actor_loss + self.value_coef * critic_loss - self.entropy_coef * entropy
        
        # Optimize
        self.optimizer.zero_grad()
        loss.backward()
        self.optimizer.step()
        
        # Clear stored transitions
        self.states.clear()
        self.actions.clear()
        self.rewards.clear()
        self.log_probs.clear()
        self.values.clear()
        
        return loss.item()
    
    def reset(self):
        """Reset the agent's stored transitions."""
        self.states.clear()
        self.actions.clear()
        self.rewards.clear()
        self.log_probs.clear()
        self.values.clear()
    
    def save(self, filepath):
        """Save the agent's network parameters."""
        torch.save(self.network.state_dict(), filepath)
    
    def load(self, filepath):
        """Load the agent's network parameters."""
        self.network.load_state_dict(torch.load(filepath))
        self.network.eval()
