"""Menu app - displays list of available apps with navigation."""

from typing import List, Sequence
from ..app_interface import DisplayApp


class MenuApp(DisplayApp):
    """Displays menu of available apps."""
    
    def __init__(self, app_list: Sequence[DisplayApp]):
        super().__init__("Menu", "App selection menu")
        self.app_list = list(app_list)
        self.current_index = 0
    
    async def fetch_data(self) -> List[str]:
        """Return formatted menu display."""
        lines = []
        
        for i, app in enumerate(self.app_list):
            if i == self.current_index:
                lines.append(f"> {app.get_display_name()} <")
            else:
                lines.append(f"  {app.get_display_name()}")
        
        return lines
    
    async def handle_input(self, key: str) -> bool:
        """Handle menu navigation."""
        if key == 'UP':
            self.current_index = (self.current_index - 1) % len(self.app_list)
        elif key == 'DOWN':
            self.current_index = (self.current_index + 1) % len(self.app_list)
        elif key == 'QUIT':
            return False
        
        return True
