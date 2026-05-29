import unittest
import numpy as np
import torch
from actor_critic_agent import ActorCriticAgent, ActorCriticNetwork


class TestActorCriticNetwork(unittest.TestCase):
    """Test cases for the ActorCriticNetwork class."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.state_dim = 4
        self.action_dim = 2
        self.batch_size = 3
        self.network = ActorCriticNetwork(self.state_dim, self.action_dim)
    
    def test_network_output_shapes(self):
        """Test that network outputs have correct shapes."""
        state = torch.randn(self.batch_size, self.state_dim)
        action_probs, state_value = self.network(state)
        
        self.assertEqual(action_probs.shape, (self.batch_size, self.action_dim))
        self.assertEqual(state_value.shape, (self.batch_size, 1))
    
    def test_action_probs_sum_to_one(self):
        """Test that action probabilities sum to 1."""
        state = torch.randn(self.batch_size, self.state_dim)
        action_probs, _ = self.network(state)
        
        prob_sums = action_probs.sum(dim=1)
        self.assertTrue(torch.allclose(prob_sums, torch.ones(self.batch_size)))
    
    def test_single_state_input(self):
        """Test network with single state input."""
        state = torch.randn(1, self.state_dim)
        action_probs, state_value = self.network(state)
        
        self.assertEqual(action_probs.shape, (1, self.action_dim))
        self.assertEqual(state_value.shape, (1, 1))


class TestActorCriticAgent(unittest.TestCase):
    """Test cases for the ActorCriticAgent class."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.state_dim = 4
        self.action_dim = 2
        self.agent = ActorCriticAgent(self.state_dim, self.action_dim)
    
    def test_select_action(self):
        """Test action selection."""
        state = np.array([0.1, 0.2, 0.3, 0.4])
        action = self.agent.select_action(state)
        
        self.assertIsInstance(action, int)
        self.assertGreaterEqual(action, 0)
        self.assertLess(action, self.action_dim)
    
    def test_store_transition(self):
        """Test storing transitions."""
        state = np.array([0.1, 0.2, 0.3, 0.4])
        reward = 1.0
        
        self.agent.store_transition(state, reward)
        
        self.assertEqual(len(self.agent.states), 1)
        self.assertEqual(len(self.agent.rewards), 1)
        self.assertEqual(self.agent.rewards[0], reward)
    
    def test_compute_returns(self):
        """Test return computation."""
        rewards = [1.0, 2.0, 3.0]
        self.agent.rewards = rewards
        
        returns = self.agent.compute_returns(last_value=0.0)
        
        # Check that returns are computed correctly
        expected_returns = []
        discounted_sum = 0.0
        for reward in reversed(rewards):
            discounted_sum = reward + self.agent.gamma * discounted_sum
            expected_returns.insert(0, discounted_sum)
        
        for i, (actual, expected) in enumerate(zip(returns, expected_returns)):
            self.assertAlmostEqual(actual, expected, places=6)
    
    def test_train(self):
        """Test training step."""
        # Store some transitions
        for _ in range(10):
            state = np.random.randn(self.state_dim)
            reward = np.random.randn()
            self.agent.store_transition(state, reward)
            self.agent.select_action(state)
        
        # Perform training
        loss = self.agent.train(last_value=0.0)
        
        self.assertIsInstance(loss, float)
        self.assertGreaterEqual(loss, 0.0)
        
        # Check that transitions were cleared
        self.assertEqual(len(self.agent.states), 0)
        self.assertEqual(len(self.agent.rewards), 0)
    
    def test_reset(self):
        """Test agent reset."""
        # Store some transitions
        state = np.array([0.1, 0.2, 0.3, 0.4])
        self.agent.store_transition(state, 1.0)
        self.agent.select_action(state)
        
        # Reset
        self.agent.reset()
        
        # Check that all lists are empty
        self.assertEqual(len(self.agent.states), 0)
        self.assertEqual(len(self.agent.actions), 0)
        self.assertEqual(len(self.agent.rewards), 0)
        self.assertEqual(len(self.agent.log_probs), 0)
        self.assertEqual(len(self.agent.values), 0)
    
    def test_save_load(self):
        """Test saving and loading agent parameters."""
        import tempfile
        import os
        
        # Save agent parameters
        with tempfile.NamedTemporaryFile(delete=False, suffix='.pth') as f:
            filepath = f.name
        
        try:
            self.agent.save(filepath)
            
            # Create new agent and load parameters
            new_agent = ActorCriticAgent(self.state_dim, self.action_dim)
            new_agent.load(filepath)
            
            # Check that parameters are the same
            for p1, p2 in zip(self.agent.network.parameters(), 
                             new_agent.network.parameters()):
                self.assertTrue(torch.allclose(p1, p2))
        finally:
            if os.path.exists(filepath):
                os.remove(filepath)


class TestActorCriticIntegration(unittest.TestCase):
    """Integration tests for the actor-critic agent."""
    
    def test_full_training_loop(self):
        """Test a complete training loop."""
        state_dim = 4
        action_dim = 2
        agent = ActorCriticAgent(state_dim, action_dim)
        
        # Simulate a short episode
        for _ in range(20):
            state = np.random.randn(state_dim)
            agent.select_action(state)
            reward = np.random.randn()
            agent.store_transition(state, reward)
        
        # Train
        loss = agent.train(last_value=0.0)
        
        # Verify training occurred
        self.assertIsInstance(loss, float)
        self.assertGreaterEqual(loss, 0.0)
        
        # Verify agent is ready for next episode
        self.assertEqual(len(agent.states), 0)
        self.assertEqual(len(agent.rewards), 0)


if __name__ == '__main__':
    unittest.main()
