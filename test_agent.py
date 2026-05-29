import numpy as np
from grid_world import GridWorldEnv
from actor_critic_agent import ActorCriticAgent

def test_agent(episodes=10, max_steps=100):
    env = GridWorldEnv(grid_size=5)
    agent = ActorCriticAgent(
        state_dim=env.observation_space.n,
        action_dim=env.action_space.n,
        learning_rate=0.001,
        gamma=0.99
    )
    
    # Train for a few episodes to get some learning
    print('Training agent...')
    for episode in range(100):
        state = env.reset()
        for step in range(max_steps):
            action = agent.select_action(state)
            next_state, reward, done, _ = env.step(action)
            state = next_state
            if done:
                break
    
    print('Testing agent...')
    total_rewards = []
    
    for episode in range(episodes):
        state = env.reset()
        episode_reward = 0
        
        for step in range(max_steps):
            action = agent.select_action(state)
            next_state, reward, done, _ = env.step(action)
            state = next_state
            episode_reward += reward
            
            if done:
                break
        
        total_rewards.append(episode_reward)
        print(f'Episode {episode + 1}: Reward = {episode_reward:.3f}, Steps = {step + 1}')
    
    print(f'Average reward over {episodes} episodes: {np.mean(total_rewards):.3f}')
    return total_rewards

if __name__ == '__main__':
    test_agent()
