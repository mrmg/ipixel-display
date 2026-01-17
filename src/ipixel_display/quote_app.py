"""Quote app for iPIXEL display - shows inspirational quotes."""

import asyncio
from typing import Dict
from .websocket_client import WebSocketDisplayClient
from .input_handler import AsyncKeyboardInput
from .quote_source import fetch_quote


SCROLL_SPEED = 50  # Scrolling text speed
SCROLL_CHAR_WIDTH_EST = 6  # Estimated character width for scroll duration calculation


class QuoteApp:
    """Displays inspirational quotes with scrolling animation."""
    
    def __init__(self, client: WebSocketDisplayClient, verbose: bool = False):
        self.client = client
        self.verbose = verbose
        self.running = False
    
    def format_quote(self, quote: Dict) -> str:
        """Format quote with author."""
        return f'"{quote.get("content", "")}" - {quote.get("author", "Unknown")}'
    
    def estimate_scroll_duration(self, text: str) -> int:
        """Estimate scroll duration based on text length."""
        char_count = len(text)
        pixels = char_count * SCROLL_CHAR_WIDTH_EST
        duration = (pixels / SCROLL_SPEED) + 2  # Add 2s padding
        return int(duration)
    
    async def display_quote(self, quote_data: Dict = None, keyboard: AsyncKeyboardInput = None) -> int:
        """
        Display a single quote.
        
        Args:
            quote_data: Quote dict with 'content' and 'author'. If None, fetches a new quote.
            keyboard: Optional keyboard input handler for interrupt checking.
        
        Returns:
            Duration in seconds that the quote was displayed.
        """
        if quote_data is None:
            if self.verbose:
                print("[Quote] Fetching quote...")
            quote_data = await fetch_quote()
            if self.verbose:
                print(f"[Quote] Got: {quote_data}")
        
        quote_text = self.format_quote(quote_data)
        duration = self.estimate_scroll_duration(quote_text)
        
        if self.verbose:
            print(f"[Quote] Displaying for {duration}s")
        
        await self.client.send_text(
            quote_text, 
            animation=1, 
            speed=SCROLL_SPEED,
            color="00ffff", 
            font="CUSONG"
        )
        
        for _ in range(duration):
            if keyboard:
                key = keyboard.get_key()
                if key == 'QUIT':
                    return duration
            
            await asyncio.sleep(1)
        
        return duration
    
    async def run(self, keyboard: AsyncKeyboardInput):
        """Main run loop - continuously display new quotes."""
        self.running = True
        
        while self.running:
            await self.display_quote(keyboard=keyboard)
            
            if not self.running:
                return
            
            await asyncio.sleep(2)
            
            if keyboard.get_key() == 'QUIT':
                self.running = False
                return
