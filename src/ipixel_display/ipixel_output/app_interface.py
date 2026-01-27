"""
Base interface for menu harness apps.

All apps implement this interface to work with the menu harness.
Apps return formatted text which the harness sends to the display.
"""

from abc import ABC, abstractmethod
from typing import List, Optional, Union, Sequence


class DisplayApp(ABC):
    """Base class for all menu harness apps."""
    
    def __init__(self, name: str, description: str):
        self.name = name
        self.description = description
    
    @abstractmethod
    async def fetch_data(self) -> Sequence[Union[str, dict]]:
        """
        Fetch and format data for display.
        
        Returns:
            List of text lines or row configs to display
        """
        pass
    
    async def handle_input(self, key: str) -> bool:
        """
        Handle button input while app is displayed.
        
        Args:
            key: Input key ('LEFT', 'RIGHT', 'SELECT', 'QUIT')
        
        Returns:
            True to continue showing this app
            False to exit app and return to menu
        """
        if key == 'QUIT':
            return False
        return True
    
    async def on_enter(self) -> None:
        """Called when app becomes active."""
        pass
    
    async def on_exit(self) -> None:
        """Called when app is deactivated."""
        pass
    
    def get_display_name(self) -> str:
        """Get name for menu display."""
        return self.name
    
    def get_description(self) -> str:
        """Get description for menu display."""
        return self.description
