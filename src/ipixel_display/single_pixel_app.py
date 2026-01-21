import asyncio
import random
from .websocket_client import WebSocketDisplayClient
from .display_utils import show_loading_screen


class SinglePixelApp:
    def __init__(self, client: WebSocketDisplayClient, verbose: bool = False):
        self.client = client
        self.verbose = verbose
    
    async def run(self, keyboard):
        """Display a single pixel in the center of the screen."""
        # Show loading screen
        await show_loading_screen(self.client, "Pixel")
        await asyncio.sleep(0.5)
        
        # Set one pixel at center of display (64x20)
        center_x = 32
        center_y = 10
        
        await self.client.set_pixel(center_x, center_y, "ff0000")  # Red pixel
        
        # Wait for 'q' to quit, or left/right to add random pixels
        while True:
            key = keyboard.get_key()
            if key == 'QUIT':
                break
            elif key in ('LEFT', 'RIGHT'):
                # Random position
                x = random.randint(0, 63)
                y = random.randint(0, 19)
                # Random color
                r = random.randint(0, 255)
                g = random.randint(0, 255)
                b = random.randint(0, 255)
                color = f"{r:02x}{g:02x}{b:02x}"
                await self.client.set_pixel(x, y, color)
            
            await asyncio.sleep(0.1)
