"""
Pixel-based renderer for snake game.
Renders directly to PIL Image without using font system.
"""

from PIL import Image, ImageDraw
from typing import Dict, Tuple


def render_snake_game_pixels(game_state: Dict) -> Image.Image:
    """
    Render snake game directly to PIL Image (64x20 pixels).
    Uses 2x2 pixel cells (32x10 cell grid) with 1px border.
    
    Colors:
    - Background: Black (0, 0, 0)
    - Border: Purple (160, 32, 240) normally, red (255, 0, 0) when dead
    - Snake head: Green (0, 255, 0)
    - Snake body: Dark green (0, 128, 0)
    - Food: Orange (255, 165, 0)
    """
    img = Image.new('RGB', (64, 20), color=(0, 0, 0))
    draw = ImageDraw.Draw(img)
    
    cell_size = 2
    border_size = 1
    
    snake = game_state['snake']
    food = game_state['food']
    game_over = game_state['game_over']
    
    draw_border(draw, border_size, game_over)
    draw_snake(draw, snake, cell_size, border_size)
    draw_food(draw, food, cell_size, border_size)
    
    return img


def draw_border(draw: ImageDraw.ImageDraw, border_size: int, game_over: bool):
    """Draw game border (purple normally, red when dead)."""
    border_color = (255, 0, 0) if game_over else (160, 32, 240)
    
    for i in range(border_size):
        draw.rectangle(
            [(i, i), (63 - i, 19 - i)],
            outline=border_color,
            width=1
        )


def draw_snake(draw: ImageDraw.ImageDraw, snake: list, cell_size: int, border_offset: int = 0):
    """Draw snake on image (accounting for border offset)."""
    for i, (x, y) in enumerate(snake):
        pixel_x = (x * cell_size) + border_offset
        pixel_y = (y * cell_size) + border_offset
        
        if i == 0:
            color = (0, 255, 0)
        else:
            color = (0, 128, 0)
        
        draw.rectangle(
            [(pixel_x, pixel_y), (pixel_x + cell_size - 1, pixel_y + cell_size - 1)],
            fill=color
        )


def draw_food(draw: ImageDraw.ImageDraw, food: Tuple[int, int], cell_size: int, border_offset: int = 0):
    """Draw food on image (orange, accounting for border offset)."""
    x, y = food
    pixel_x = (x * cell_size) + border_offset
    pixel_y = (y * cell_size) + border_offset
    
    draw.rectangle(
        [(pixel_x, pixel_y), (pixel_x + cell_size - 1, pixel_y + cell_size - 1)],
        fill=(255, 165, 0)
    )
