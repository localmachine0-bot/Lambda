import numpy as np
from grid_world import GridWorldEnv
from actor_critic_agent import ActorCriticAgent

def train_agent(episodes=1000, max_steps=100):
    env = GridWorldEnv(grid_size=5)
    agent = ActorCriticAgent(
        state_dim=env.observation_space.n,
        action_dim=env.action_space.n,
        learning_rate=0.001,
        gamma=0.99
    )
    
    rewards_history = []
    
    for episode in range(episodes):
        state = env.reset()
        episode_reward = 0
        
        states, actions, rewards, next_states, dones = [], [], [], [], []
        
        for step in range(max_steps):
            action = agent.select_action(state)
            next_state, reward, done, _ = env.step(action)
            
            states.append(state)
            actions.append(action)
            rewards.append(reward)
            next_states.append(next_state)
            dones.append(done)
            
            state = next_state
            episode_reward += reward
            
            if done:
                break
        
        # Update agent
        if len(states) > 0:
            agent.update(states, actions, rewards, next_states, dones)
        
        rewards_history.append(episode_reward)
        
        if episode % 100 == 0:
            avg_reward = np.mean(rewards_history[-100:])
            print(f'Episode {episode}, Average Reward: {avg_reward:.3f}')
    
    return agent, rewards_history

if __name__ == '__main__':
    agent, rewards = train_agent()
    print(f'Final average reward: {np.mean(rewards[-100:]):.3f}')
