"""
Snake game implementation for ipixel-output display.
Handles game logic, collision detection, and state management.
"""

import asyncio
import random
from enum import Enum
from typing import List, Tuple, Optional
from collections import deque


class Direction(Enum):
    """Snake movement directions."""
    UP = (0, -1)
    DOWN = (0, 1)
    LEFT = (-1, 0)
    RIGHT = (1, 0)


class SnakeGame:
    """Snake game logic and state management."""
    
    def __init__(self, width: int = 64, height: int = 20, grid_size: int = 2, border_size: int = 1):
        """
        Initialize snake game.
        
        Args:
            width: Display width in pixels (64)
            height: Display height in pixels (20)
            grid_size: Pixels per grid cell (2x2 = 32x10 cell grid)
            border_size: Border size in pixels (reduces playable area)
        """
        self.width = width
        self.height = height
        self.grid_size = grid_size
        self.border_size = border_size
        
        # Playable area (accounting for border)
        playable_width = width - (2 * border_size)
        playable_height = height - (2 * border_size)
        
        # Grid dimensions (in cells, not pixels, within playable area)
        self.grid_width = playable_width // grid_size
        self.grid_height = playable_height // grid_size
        
        # Snake body (list of (x, y) tuples in grid coordinates within playable area)
        # Start in center
        start_x = self.grid_width // 2
        start_y = self.grid_height // 2
        self.snake = deque([
            (start_x, start_y),
            (start_x - 1, start_y),
            (start_x - 2, start_y),
        ])
        
        self.direction = Direction.RIGHT
        self.next_direction = Direction.RIGHT
        self.food = self._spawn_food()
        self.score = 0
        self.game_over = False
        self.move_interval = 1
        self.frame_count = self.move_interval - 1  # Move every 5 frames (~2 moves per second at 10 FPS)
        
    def _spawn_food(self) -> Tuple[int, int]:
        """Spawn food at random location not occupied by snake."""
        while True:
            x = random.randint(0, self.grid_width - 1)
            y = random.randint(0, self.grid_height - 1)
            if (x, y) not in self.snake:
                return (x, y)
    
    def set_direction(self, direction: Direction):
        """
        Set the next direction for the snake.
        Prevents 180-degree turns (can't go directly opposite).
        """
        # Prevent reversing into self
        head_x, head_y = self.snake[0]
        next_x, next_y = self.direction.value
        
        # Check if new direction is opposite of current
        new_x, new_y = direction.value
        if (new_x, new_y) == (-next_x, -next_y):
            return  # Ignore 180-degree turn
        
        self.next_direction = direction
    
    def update(self) -> bool:
        """
        Update game state. Called once per frame.
        
        Returns:
            True if game is still running, False if game over.
        """
        if self.game_over:
            return False
        
        self.frame_count += 1
        
        # Move snake every move_interval frames
        if self.frame_count % self.move_interval != 0:
            return True
        
        # Apply next direction
        self.direction = self.next_direction
        
        # Calculate new head position
        head_x, head_y = self.snake[0]
        dx, dy = self.direction.value
        new_x = head_x + dx
        new_y = head_y + dy
        
        # Check wall collision
        if new_x < 0 or new_x >= self.grid_width or new_y < 0 or new_y >= self.grid_height:
            self.game_over = True
            return False
        
        # Check self collision
        if (new_x, new_y) in self.snake:
            self.game_over = True
            return False
        
        # Move snake
        self.snake.appendleft((new_x, new_y))
        
        # Check food collision
        if (new_x, new_y) == self.food:
            self.score += 10
            self.food = self._spawn_food()
        else:
            # Remove tail if no food eaten
            self.snake.pop()
        
        return True
    
    def get_state(self) -> dict:
        """Get current game state for rendering."""
        return {
            'snake': list(self.snake),
            'food': self.food,
            'score': self.score,
            'game_over': self.game_over,
            'grid_width': self.grid_width,
            'grid_height': self.grid_height,
            'grid_size': self.grid_size,
        }
