import numpy as np
import gym
from gym import spaces

class GridWorldEnv(gym.Env):
    def __init__(self, grid_size=5):
        super(GridWorldEnv, self).__init__()
        self.grid_size = grid_size
        self.action_space = spaces.Discrete(4)  # 0: up, 1: right, 2: down, 3: left
        self.observation_space = spaces.Discrete(grid_size * grid_size)
        
        # Define goal position
        self.goal_position = (grid_size - 1, grid_size - 1)
        self.reset()
    
    def reset(self):
        self.current_position = (0, 0)
        return self._get_observation()
    
    def step(self, action):
        # Move according to action
        row, col = self.current_position
        if action == 0:  # up
            row = max(0, row - 1)
        elif action == 1:  # right
            col = min(self.grid_size - 1, col + 1)
        elif action == 2:  # down
            row = min(self.grid_size - 1, row + 1)
        elif action == 3:  # left
            col = max(0, col - 1)
        
        self.current_position = (row, col)
        
        # Check if goal reached
        if self.current_position == self.goal_position:
            reward = 1.0
            done = True
        else:
            reward = -0.01  # Small penalty for each step
            done = False
        
        return self._get_observation(), reward, done, {}
    
    def _get_observation(self):
        return self.current_position[0] * self.grid_size + self.current_position[1]
    
    def render(self, mode='human'):
        grid = np.zeros((self.grid_size, self.grid_size))
        grid[self.current_position] = 1
        grid[self.goal_position] = 2
        print(grid)
