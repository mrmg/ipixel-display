"""Snake game app - interactive game."""

from typing import List, Union, Sequence
from ..app_interface import DisplayApp


class SnakeApp(DisplayApp):
    """Snake game as a menu app."""
    
    def __init__(self):
        super().__init__("Snake", "Classic snake game")
        self.game_started = False
    
    async def fetch_data(self) -> Sequence[Union[str, dict]]:
        """Return snake game status."""
        if not self.game_started:
            return ["Press SELECT", "to start Snake"]
        return ["Snake Game", "Running..."]
    
    async def handle_input(self, key: str) -> bool:
        """Handle snake game input."""
        if key == 'SELECT':
            self.game_started = True
        elif key == 'QUIT':
            self.game_started = False
            return False
        
        return True
    
    async def on_exit(self) -> None:
        """Reset game on exit."""
        self.game_started = False
