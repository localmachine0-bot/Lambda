import numpy as np
import gym
from gym import spaces

class GridWorldEnv(gym.Env):
    def __init__(self, size=5):
        super(GridWorldEnv, self).__init__()
        self.size = size
        self.action_space = spaces.Discrete(4)  # 0: up, 1: right, 2: down, 3: left
        self.observation_space = spaces.Discrete(size * size)
        
        # Define goal position
        self.goal_pos = (size - 1, size - 1)
        
        # Define obstacles
        self.obstacles = [
            (1, 1), (1, 2), (2, 1)
        ]
        
        self.reset()
    
    def reset(self):
        self.current_pos = (0, 0)
        return self._get_state()
    
    def step(self, action):
        # Move according to action
        if action == 0:  # up
            new_pos = (max(0, self.current_pos[0] - 1), self.current_pos[1])
        elif action == 1:  # right
            new_pos = (self.current_pos[0], min(self.size - 1, self.current_pos[1] + 1))
        elif action == 2:  # down
            new_pos = (min(self.size - 1, self.current_pos[0] + 1), self.current_pos[1])
        elif action == 3:  # left
            new_pos = (self.current_pos[0], max(0, self.current_pos[1] - 1))
        
        # Check if new position is valid
        if new_pos in self.obstacles:
            reward = -10
            done = False
        elif new_pos == self.goal_pos:
            reward = 100
            done = True
        else:
            reward = -1
            done = False
        
        self.current_pos = new_pos
        state = self._get_state()
        
        return state, reward, done, {}
    
    def _get_state(self):
        return self.current_pos[0] * self.size + self.current_pos[1]
    
    def render(self, mode='human'):
        grid = np.zeros((self.size, self.size))
        grid[self.current_pos] = 1  # Agent
        grid[self.goal_pos] = 2  # Goal
        for obs in self.obstacles:
            grid[obs] = -1  # Obstacles
        print(grid)
