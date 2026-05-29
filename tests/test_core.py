import unittest
import torch
import numpy as np
from src.core import ActorCritic, ActorCriticAgent

class TestActorCriticModel(unittest.TestCase):
    def test_forward_shape(self):
        model = ActorCritic(state_dim=10, action_dim=4)
        state = torch.randn(1, 10)
        action_probs, value = model(state)
        self.assertEqual(action_probs.shape, (1, 4))
        self.assertEqual(value.shape, (1, 1))

class TestActorCriticAgent(unittest.TestCase):
    def test_act(self):
        agent = ActorCriticAgent(state_dim=10, action_dim=4)
        state = np.random.rand(10)
        action = agent.act(state)
        self.assertIn(action, [0, 1, 2, 3])

    def test_update(self):
        agent = ActorCriticAgent(state_dim=10, action_dim=4)
        states = np.random.rand(5, 10)
        actions = np.random.randint(0, 4, 5)
        rewards = np.random.rand(5)
        next_states = np.random.rand(5, 10)
        dones = np.array([0, 0, 1, 0, 1])
        loss = agent.update(states, actions, rewards, next_states, dones)
        self.assertIsInstance(loss, float)

if __name__ == '__main__':
    unittest.main()
