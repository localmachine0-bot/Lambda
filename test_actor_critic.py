import unittest
import torch
import torch.nn as nn
from actor_critic import ActorCritic

class TestActorCritic(unittest.TestCase):
    def setUp(self):
        self.state_dim = 4
        self.action_dim = 2
        self.hidden_dim = 64
        self.agent = ActorCritic(self.state_dim, self.action_dim, self.hidden_dim)
        self.actor_optimizer = torch.optim.Adam(self.agent.actor.parameters(), lr=0.01)
        self.critic_optimizer = torch.optim.Adam(self.agent.critic.parameters(), lr=0.01)
        
    def test_initialization(self):
        self.assertEqual(self.agent.state_dim, self.state_dim)
        self.assertEqual(self.agent.action_dim, self.action_dim)
        self.assertIsInstance(self.agent.shared, nn.Sequential)
        self.assertIsInstance(self.agent.actor, nn.Linear)
        self.assertIsInstance(self.agent.critic, nn.Linear)
        
    def test_forward(self):
        state = torch.randn(1, self.state_dim)
        action_probs, value = self.agent.forward(state)
        self.assertEqual(action_probs.shape, (1, self.action_dim))
        self.assertEqual(value.shape, (1, 1))
        self.assertTrue(torch.all(action_probs >= 0))
        self.assertTrue(torch.all(action_probs <= 1))
        self.assertAlmostEqual(action_probs.sum().item(), 1.0, places=5)
        
    def test_act_deterministic(self):
        state = torch.randn(1, self.state_dim)
        action, value = self.agent.act(state, deterministic=True)
        self.assertIsInstance(action, torch.Tensor)
        self.assertEqual(action.shape, torch.Size([]))
        self.assertEqual(value.shape, (1, 1))
        
    def test_act_stochastic(self):
        state = torch.randn(1, self.state_dim)
        action, value = self.agent.act(state, deterministic=False)
        self.assertIsInstance(action, torch.Tensor)
        self.assertEqual(action.shape, torch.Size([]))
        self.assertEqual(value.shape, (1, 1))
        
    def test_update(self):
        state = torch.randn(1, self.state_dim)
        action = torch.randint(0, self.action_dim, (1,))
        reward = torch.tensor([1.0])
        next_state = torch.randn(1, self.state_dim)
        done = torch.tensor([0.0])
        
        actor_loss, critic_loss = self.agent.update(
            state, action, reward, next_state, done, 
            self.actor_optimizer, self.critic_optimizer
        )
        
        self.assertIsInstance(actor_loss, float)
        self.assertIsInstance(critic_loss, float)
        self.assertGreaterEqual(actor_loss, 0)
        self.assertGreaterEqual(critic_loss, 0)
        
    def test_update_with_done(self):
        state = torch.randn(1, self.state_dim)
        action = torch.randint(0, self.action_dim, (1,))
        reward = torch.tensor([1.0])
        next_state = torch.randn(1, self.state_dim)
        done = torch.tensor([1.0])
        
        actor_loss, critic_loss = self.agent.update(
            state, action, reward, next_state, done, 
            self.actor_optimizer, self.critic_optimizer
        )
        
        self.assertIsInstance(actor_loss, float)
        self.assertIsInstance(critic_loss, float)
        self.assertGreaterEqual(actor_loss, 0)
        self.assertGreaterEqual(critic_loss, 0)

if __name__ == '__main__':
    unittest.main()
