"""Clock app for iPIXEL display - multi-style clock with random selection."""

import asyncio
import tempfile
import os
import random
import time
from datetime import datetime
from typing import Optional
from PIL import Image, ImageDraw

from .websocket_client import WebSocketDisplayClient
from .input_handler import AsyncKeyboardInput
from .display_utils import load_font_map
from .clock_styles import ALL_STYLES


# Display dimensions
WIDTH = 64
HEIGHT = 20

# Legacy configuration (kept for backwards compatibility)
TIME_Y = 6
PULSE_DOT_X = WIDTH // 2
PULSE_DOT_Y = HEIGHT - 2
TIME_COLOR = (255, 255, 255)
PULSE_COLOR = (0, 150, 255)
BG_COLOR = (0, 0, 0)
CHAR_WIDTH = 3
CHAR_HEIGHT = 5
CHAR_SPACING = 1


class ClockApp:
    """Displays current time with randomly selected visual style."""

    def __init__(self, client: WebSocketDisplayClient, verbose: bool = False):
        self.client = client
        self.verbose = verbose
        self.running = False
        self.font_map = load_font_map()
        self.style = None  # Will be set when run() is called
    
    def _text_width(self, text: str) -> int:
        """Calculate pixel width of text string."""
        if not text:
            return 0

        total = 0
        text_upper = text.upper()
        for i, char in enumerate(text_upper):
            if char in self.font_map:
                total += CHAR_WIDTH
                if i < len(text_upper) - 1:
                    total += CHAR_SPACING

        return total
    
    def _render_text(
        self,
        img: Image.Image,
        text: str,
        x: int,
        y: int,
        color: tuple
    ):
        """
        Render text on image using shared bitmap font.

        Args:
            img: PIL Image to draw on
            text: Text string to render
            x, y: Top-left position
            color: RGB color tuple
        """
        pixels = img.load()
        current_x = x

        for char in text.upper():
            if char not in self.font_map:
                continue

            bitmap = self.font_map[char]

            for row_idx, row in enumerate(bitmap):
                for col_idx, pixel in enumerate(row):
                    if pixel:
                        px = current_x + col_idx
                        py = y + row_idx
                        if 0 <= px < img.width and 0 <= py < img.height:
                            pixels[px, py] = color

            current_x += CHAR_WIDTH + CHAR_SPACING
    
    def create_clock_image(self, show_pulse: bool = False) -> Image.Image:
        """
        Create clock display image.
        
        Args:
            show_pulse: If True, show pulse dot (for subtle animation)
        
        Returns:
            PIL Image with current time
        """
        img = Image.new('RGB', (WIDTH, HEIGHT), color=BG_COLOR)
        
        # Get current time
        now = datetime.now()
        time_str = now.strftime("%H:%M")
        
        # Calculate centered position
        text_width = self._text_width(time_str)
        time_x = (WIDTH - text_width) // 2
        
        # Render time
        self._render_text(img, time_str, time_x, TIME_Y, TIME_COLOR)
        
        # Add subtle pulse dot (optional)
        if show_pulse:
            pixels = img.load()
            pixels[PULSE_DOT_X, PULSE_DOT_Y] = PULSE_COLOR
        
        return img
    
    def _select_random_style(self):
        """Select a random clock style."""
        style_class = random.choice(ALL_STYLES)
        self.style = style_class()
        if self.verbose:
            print(f"[Clock] Selected style: {self.style.name}")

    async def display_once(
        self,
        keyboard: Optional[AsyncKeyboardInput] = None,
        duration: int = 10,
        interrupt_check = None
    ) -> int:
        """
        Display clock once (with updates based on style's update_interval).

        Args:
            keyboard: Optional keyboard input handler
            duration: How long to display in seconds
            interrupt_check: Optional callable that returns True if should interrupt

        Returns:
            Actual duration displayed in seconds
        """
        if self.verbose:
            print(f"[Clock] Displaying for {duration}s")

        # Select a style if not already selected
        if self.style is None:
            self._select_random_style()

        start_time = time.time()

        while (time.time() - start_time) < duration:
            # Check for interrupts
            if keyboard and keyboard.get_key() == 'QUIT':
                self.running = False
                return int(time.time() - start_time)

            if interrupt_check and interrupt_check():
                return int(time.time() - start_time)

            # Get current time
            now = datetime.now()

            # Render using the selected style
            img = self.style.render(now.hour, now.minute, now.second)

            # Send to display
            with tempfile.NamedTemporaryFile(suffix=".bmp", delete=False) as tmp:
                img.save(tmp.name, format="BMP")
                tmp_path = tmp.name

            try:
                await self.client.send_image(tmp_path)
            finally:
                os.unlink(tmp_path)

            # Update based on style's preferred interval
            await asyncio.sleep(self.style.update_interval)

        return duration
    
    async def run(self, keyboard: AsyncKeyboardInput):
        """Main run loop - continuously display clock with random style."""
        self.running = True

        # Select a random style for this session
        self._select_random_style()

        try:
            while self.running:
                await self.display_once(keyboard=keyboard, duration=60)

                # Check for quit
                if keyboard.get_key() == 'QUIT':
                    self.running = False
                    return

        except KeyboardInterrupt:
            pass
        finally:
            self.running = False
            self.style = None  # Reset style for next run
