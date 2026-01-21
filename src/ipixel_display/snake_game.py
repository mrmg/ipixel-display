import asyncio
import random
from collections import deque
from typing import Tuple, Optional
from .websocket_client import WebSocketDisplayClient
from .display_utils import show_loading_screen


WIDTH = 64
HEIGHT = 20


class SnakeGame:
    def __init__(self, client: WebSocketDisplayClient):
        self.client = client
        start_x = WIDTH // 2
        start_y = HEIGHT // 2
        self.snake = deque([
            (start_x - i, start_y) for i in range(10)
        ])
        self.direction = (1, 0)
        self.food = self._spawn_food()
        self.running = True
        self.score = 0
        self.old_tail: Optional[Tuple[int, int]] = None
        self.grow_count = 0
        self.food_drawn = False
        self.render_head = True
        
    def _spawn_food(self) -> Tuple[int, int]:
        while True:
            food = (random.randint(0, WIDTH - 1), random.randint(0, HEIGHT - 1))
            if food not in self.snake:
                return food
    
    def change_direction(self, new_direction: Tuple[int, int]):
        opposite = (-self.direction[0], -self.direction[1])
        if new_direction != opposite:
            self.direction = new_direction
    
    def update(self) -> bool:
        head_x, head_y = self.snake[0]
        new_x = head_x + self.direction[0]
        new_y = head_y + self.direction[1]
        
        if new_x < 0 or new_x >= WIDTH or new_y < 0 or new_y >= HEIGHT:
            return False
        
        new_head = (new_x, new_y)
        
        if new_head in self.snake:
            return False
        
        self.snake.appendleft(new_head)
        
        if new_head == self.food:
            self.score += 1
            self.food = self._spawn_food()
            self.grow_count = 10
            self.old_tail = None
            self.food_drawn = False
            return True
        else:
            if self.grow_count > 0:
                self.grow_count -= 1
                self.old_tail = None
            else:
                self.old_tail = self.snake.pop()
        
        return True
    
    async def render(self):
        # Update score on log line in ASCII mode
        if self.client.ascii_display.enabled:
            self.client.set_log_message(f"Score: {self.score} | Use arrow keys | Press Q to quit")
        
        if self.render_head:
            head = self.snake[0]
            await self.client.set_pixel(head[0], head[1], "00ff00")
            
            if not self.food_drawn:
                await self.client.set_pixel(self.food[0], self.food[1], "ff8800")
                self.food_drawn = True
        else:
            if self.old_tail:
                await self.client.set_pixel(self.old_tail[0], self.old_tail[1], "000000")
        
        self.render_head = not self.render_head
    
    def get_border_pixels(self, start_x: int, start_y: int):
        pixels = []
        
        if start_y == 0:
            x = start_x
            for i in range(start_x, WIDTH):
                pixels.append((i, 0))
            for i in range(1, HEIGHT):
                pixels.append((WIDTH - 1, i))
            for i in range(WIDTH - 2, -1, -1):
                pixels.append((i, HEIGHT - 1))
            for i in range(HEIGHT - 2, 0, -1):
                pixels.append((0, i))
            for i in range(1, start_x):
                pixels.append((i, 0))
        elif start_y == HEIGHT - 1:
            x = start_x
            for i in range(start_x, -1, -1):
                pixels.append((i, HEIGHT - 1))
            for i in range(HEIGHT - 2, -1, -1):
                pixels.append((0, i))
            for i in range(1, WIDTH):
                pixels.append((i, 0))
            for i in range(1, HEIGHT):
                pixels.append((WIDTH - 1, i))
            for i in range(WIDTH - 2, start_x, -1):
                pixels.append((i, HEIGHT - 1))
        elif start_x == 0:
            y = start_y
            for i in range(start_y, -1, -1):
                pixels.append((0, i))
            for i in range(1, WIDTH):
                pixels.append((i, 0))
            for i in range(1, HEIGHT):
                pixels.append((WIDTH - 1, i))
            for i in range(WIDTH - 2, -1, -1):
                pixels.append((i, HEIGHT - 1))
            for i in range(HEIGHT - 2, start_y, -1):
                pixels.append((0, i))
        elif start_x == WIDTH - 1:
            y = start_y
            for i in range(start_y, HEIGHT):
                pixels.append((WIDTH - 1, i))
            for i in range(WIDTH - 2, -1, -1):
                pixels.append((i, HEIGHT - 1))
            for i in range(HEIGHT - 2, -1, -1):
                pixels.append((0, i))
            for i in range(1, WIDTH):
                pixels.append((i, 0))
            for i in range(1, start_y):
                pixels.append((WIDTH - 1, i))
        else:
            for i in range(WIDTH):
                pixels.append((i, 0))
            for i in range(1, HEIGHT):
                pixels.append((WIDTH - 1, i))
            for i in range(WIDTH - 2, -1, -1):
                pixels.append((i, HEIGHT - 1))
            for i in range(HEIGHT - 2, 0, -1):
                pixels.append((0, i))
        
        return pixels
    
    async def death_animation(self, death_x: int, death_y: int, keyboard):
        border_pixels = self.get_border_pixels(death_x, death_y)
        
        for pixel in border_pixels:
            key = keyboard.get_key()
            if key == 'QUIT':
                return
            
            await self.client.set_pixel(pixel[0], pixel[1], "ff0000")
            await asyncio.sleep(0.0167)
    
    async def run(self, keyboard):
        frame_count = 0
        death_pos = None
        
        # Show loading screen
        await show_loading_screen(self.client, "Snake")
        await asyncio.sleep(0.5)
        
        # Clear screen before starting
        await self.client.clear_screen()
        
        await self.client.set_pixel(self.food[0], self.food[1], "ff8800")
        self.food_drawn = True
        
        while self.running:
            key = keyboard.get_key()
            
            if key == 'UP':
                self.change_direction((0, -1))
            elif key == 'DOWN':
                self.change_direction((0, 1))
            elif key == 'LEFT':
                self.change_direction((-1, 0))
            elif key == 'RIGHT':
                self.change_direction((1, 0))
            elif key == 'QUIT':
                self.running = False
                break
            
            if frame_count % 2 == 0:
                head_x, head_y = self.snake[0]
                new_x = head_x + self.direction[0]
                new_y = head_y + self.direction[1]
                
                if not self.update():
                    if new_x < 0:
                        death_pos = (0, head_y)
                    elif new_x >= WIDTH:
                        death_pos = (WIDTH - 1, head_y)
                    elif new_y < 0:
                        death_pos = (head_x, 0)
                    elif new_y >= HEIGHT:
                        death_pos = (head_x, HEIGHT - 1)
                    else:
                        death_pos = (WIDTH // 2, 0)
                    
                    self.running = False
                    break
            
            await self.render()
            frame_count += 1
            await asyncio.sleep(0.0167)
        
        if death_pos:
            await self.death_animation(death_pos[0], death_pos[1], keyboard)
