"""
WebSocket-based display for snake game with delta updates.

Provides a more performant alternative to BLE frame-by-frame image sending.
Uses JSON delta commands to send only changed pixels instead of full images.
"""

import asyncio
import json
import sys
from typing import Dict, Optional, Tuple, Set, List
from dataclasses import asdict, dataclass


@dataclass
class GameFrame:
    """Represents a game frame state."""
    snake: List[Tuple[int, int]]
    food: Tuple[int, int]
    score: int
    game_over: bool
    grid_width: int
    grid_height: int
    grid_size: int


class WebSocketGameDelta:
    """Manages delta updates between game frames."""
    
    def __init__(self):
        self.previous_frame: Optional[GameFrame] = None
    
    def get_delta_command(self, current_state: Dict) -> Dict:
        """
        Generate a WebSocket command with only changed pixels.
        
        For initial frame, sends full state.
        For subsequent frames, sends only what changed.
        """
        current_frame = GameFrame(
            snake=current_state['snake'],
            food=current_state['food'],
            score=current_state['score'],
            game_over=current_state['game_over'],
            grid_width=current_state['grid_width'],
            grid_height=current_state['grid_height'],
            grid_size=current_state['grid_size']
        )
        
        if self.previous_frame is None:
            # First frame: send everything
            command = {
                "command": "draw_snake_game",
                "full_state": True,
                "snake": current_frame.snake,
                "food": current_frame.food,
                "score": current_frame.score,
                "game_over": current_frame.game_over,
                "grid_width": current_frame.grid_width,
                "grid_height": current_frame.grid_height,
                "grid_size": current_frame.grid_size
            }
        else:
            # Delta: only send what changed
            prev_snake_set = set(tuple(p) for p in self.previous_frame.snake)
            curr_snake_set = set(tuple(p) for p in current_frame.snake)
            
            added_cells = list(curr_snake_set - prev_snake_set)
            removed_cells = list(prev_snake_set - curr_snake_set)
            food_changed = current_frame.food != self.previous_frame.food
            game_over_changed = current_frame.game_over != self.previous_frame.game_over
            
            command = {
                "command": "update_snake_delta",
                "added_cells": added_cells,
                "removed_cells": removed_cells,
                "food": current_frame.food if food_changed else None,
                "score": current_frame.score,
                "game_over": current_frame.game_over,
                "border_update": game_over_changed
            }
        
        self.previous_frame = current_frame
        return command
    
    def command_to_json(self, command: Dict) -> str:
        """Convert command to JSON string."""
        return json.dumps(command, separators=(',', ':'))


class WebSocketDisplayRenderer:
    """Renders snake game to terminal for testing without actual device."""
    
    def __init__(self):
        self.last_rendered_state = None
    
    def render_frame(self, game_state: Dict):
        """Render game state to terminal."""
        import os
        os.system('clear' if os.name == 'posix' else 'cls')
        
        snake = game_state['snake']
        food = game_state['food']
        score = game_state['score']
        game_over = game_state['game_over']
        grid_width = game_state['grid_width']
        grid_height = game_state['grid_height']
        grid_size = game_state['grid_size']
        
        # Draw border
        border_color = '\033[91m' if game_over else '\033[95m'
        reset = '\033[0m'
        
        print(border_color + "┌" + "─" * (grid_width * 2) + "┐" + reset)
        
        # Draw grid
        snake_set = set(snake)
        for y in range(grid_height):
            print(border_color + "│" + reset, end='')
            for x in range(grid_width):
                if (x, y) == food:
                    print('\033[33m●\033[0m', end='')
                elif (x, y) in snake_set:
                    if (x, y) == snake[0]:
                        print('\033[92m●\033[0m', end='')
                    else:
                        print('\033[32m●\033[0m', end='')
                else:
                    print('·', end='')
            print(border_color + "│" + reset)
        
        print(border_color + "└" + "─" * (grid_width * 2) + "┘" + reset)
        
        status = f"Score: {score}"
        if game_over:
            status += " [GAME OVER]"
        print(status)


async def send_websocket_command(
    ws_uri: str,
    command: Dict,
    timeout: float = 1.0
) -> bool:
    """Send a command via WebSocket."""
    try:
        from websockets.sync.client import connect
        
        with connect(ws_uri) as websocket:
            json_str = json.dumps(command, separators=(',', ':'))
            websocket.send(json_str)
            return True
    except Exception as e:
        print(f"WebSocket error: {e}", file=sys.stderr)
        return False


def send_text_via_websocket(
    ws_uri: str,
    text: str,
    speed: int = 80,
    color: str = "ffffff",
    animation: int = 0,
    verbose: bool = False
) -> bool:
    """
    Send text to LED display via WebSocket.
    
    Args:
        ws_uri: WebSocket server URI (e.g., 'ws://localhost:4444')
        text: Text to display
        speed: Animation speed (0-100). Defaults to 80.
        color: Text color in hex (e.g., 'ffffff' for white). Defaults to white.
        animation: Animation type (0-7, except 3 and 4). Defaults to 0 (no animation).
        verbose: Show debug output
    
    Returns:
        True if successful, False otherwise
    """
    try:
        from websockets.sync.client import connect
        
        command = {
            "command": "send_text",
            "params": [
                f"text={text}",
                f"speed={speed}",
                f"color={color}",
                f"animation={animation}"
            ]
        }
        
        if verbose:
            print(f"Sending text via WebSocket: {ws_uri}", file=sys.stderr)
            print(f"  Text: {text}", file=sys.stderr)
            print(f"  Speed: {speed}, Color: {color}, Animation: {animation}", file=sys.stderr)
        
        with connect(ws_uri) as websocket:
            json_str = json.dumps(command, separators=(',', ':'))
            websocket.send(json_str)
            
            if verbose:
                print(f"✅ Text sent successfully", file=sys.stderr)
            return True
    
    except Exception as e:
        print(f"❌ WebSocket error sending text: {e}", file=sys.stderr)
        return False


async def snake_game_websocket_loop(
    keyboard,
    ws_uri: Optional[str] = None,
    verbose: bool = False,
    terminal_only: bool = False
):
    """
    Run snake game with WebSocket delta updates.
    
    Args:
        keyboard: AsyncKeyboardInput instance
        ws_uri: WebSocket server URI (e.g., 'ws://localhost:4444')
        verbose: Show debug output
        terminal_only: Render to terminal instead of sending to device
    """
    from .snake import SnakeGame, Direction
    
    game = SnakeGame(width=64, height=20, grid_size=2)
    delta_manager = WebSocketGameDelta()
    renderer = WebSocketDisplayRenderer()
    
    if verbose:
        print("Snake game started (WebSocket mode).", file=sys.stderr)
        if ws_uri:
            print(f"Connecting to WebSocket: {ws_uri}", file=sys.stderr)
        else:
            print("Running in terminal-only mode.", file=sys.stderr)
    
    frame_count = 0
    
    while not game.game_over:
        # Handle input
        key = keyboard.get_key()
        if key == 'UP':
            game.set_direction(Direction.UP)
        elif key == 'DOWN':
            game.set_direction(Direction.DOWN)
        elif key == 'LEFT':
            game.set_direction(Direction.LEFT)
        elif key == 'RIGHT':
            game.set_direction(Direction.RIGHT)
        elif key == 'QUIT':
            break
        
        game.update()
        game_state = game.get_state()
        frame_count += 1
        
        # Generate delta command
        command = delta_manager.get_delta_command(game_state)
        
        # Send to device or render to terminal
        if terminal_only or ws_uri is None:
            renderer.render_frame(game_state)
        elif ws_uri:
            await send_websocket_command(ws_uri, command)
            if verbose and frame_count % 10 == 0:
                print(f"Frame {frame_count}: delta command sent", file=sys.stderr)
        
        # Frame delay
        await asyncio.sleep(0.0667)  # ~15 FPS
    
    if verbose:
        print(f"Game Over! Final Score: {game.score}", file=sys.stderr)
