import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.distributions import Categorical

class ActorCritic(nn.Module):
    def __init__(self, state_dim, action_dim, hidden_dim=64):
        super(ActorCritic, self).__init__()
        self.state_dim = state_dim
        self.action_dim = action_dim
        
        # Shared layers
        self.shared = nn.Sequential(
            nn.Linear(state_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, hidden_dim),
            nn.ReLU()
        )
        
        # Actor head
        self.actor = nn.Linear(hidden_dim, action_dim)
        
        # Critic head
        self.critic = nn.Linear(hidden_dim, 1)
        
    def forward(self, state):
        shared_features = self.shared(state)
        action_probs = F.softmax(self.actor(shared_features), dim=-1)
        value = self.critic(shared_features)
        return action_probs, value
    
    def act(self, state, deterministic=False):
        action_probs, value = self.forward(state)
        if deterministic:
            action = torch.argmax(action_probs, dim=-1)
        else:
            dist = Categorical(action_probs)
            action = dist.sample()
        action = action.squeeze()
        return action, value
    
    def update(self, state, action, reward, next_state, done, actor_optimizer, critic_optimizer, gamma=0.99):
        # Get current action probabilities and value
        action_probs, value = self.forward(state)
        
        # Get next state value
        _, next_value = self.forward(next_state)
        
        # Calculate target value
        target_value = reward + gamma * next_value * (1 - done)
        
        # Calculate advantages
        advantage = target_value - value
        
        # Actor loss
        dist = Categorical(action_probs)
        log_prob = dist.log_prob(action)
        actor_loss = -log_prob * advantage.detach()
        
        # Critic loss
        critic_loss = F.mse_loss(value, target_value)
        
        # Update actor
        actor_optimizer.zero_grad()
        actor_loss.backward(retain_graph=True)
        actor_optimizer.step()
        
        # Update critic
        critic_optimizer.zero_grad()
        critic_loss.backward()
        critic_optimizer.step()
        
        return actor_loss.item(), critic_loss.item()
