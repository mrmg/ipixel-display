"""ASCII display adapter for iPIXEL display - renders colored blocks in terminal."""

import sys
import os
import io
from typing import Optional, Tuple, Union


# Simple 3x5 bitmap font (subset of common characters)
SIMPLE_FONT = {
    'A': [
        [0, 1, 0],
        [1, 0, 1],
        [1, 1, 1],
        [1, 0, 1],
        [1, 0, 1],
    ],
    'B': [
        [1, 1, 0],
        [1, 0, 1],
        [1, 1, 0],
        [1, 0, 1],
        [1, 1, 0],
    ],
    'C': [
        [0, 1, 1],
        [1, 0, 0],
        [1, 0, 0],
        [1, 0, 0],
        [0, 1, 1],
    ],
    'D': [
        [1, 1, 0],
        [1, 0, 1],
        [1, 0, 1],
        [1, 0, 1],
        [1, 1, 0],
    ],
    'E': [
        [1, 1, 1],
        [1, 0, 0],
        [1, 1, 0],
        [1, 0, 0],
        [1, 1, 1],
    ],
    'F': [
        [1, 1, 1],
        [1, 0, 0],
        [1, 1, 0],
        [1, 0, 0],
        [1, 0, 0],
    ],
    'G': [
        [0, 1, 1],
        [1, 0, 0],
        [1, 0, 1],
        [1, 0, 1],
        [0, 1, 1],
    ],
    'H': [
        [1, 0, 1],
        [1, 0, 1],
        [1, 1, 1],
        [1, 0, 1],
        [1, 0, 1],
    ],
    'I': [
        [1, 1, 1],
        [0, 1, 0],
        [0, 1, 0],
        [0, 1, 0],
        [1, 1, 1],
    ],
    'J': [
        [0, 0, 1],
        [0, 0, 1],
        [0, 0, 1],
        [1, 0, 1],
        [0, 1, 0],
    ],
    'K': [
        [1, 0, 1],
        [1, 0, 1],
        [1, 1, 0],
        [1, 0, 1],
        [1, 0, 1],
    ],
    'L': [
        [1, 0, 0],
        [1, 0, 0],
        [1, 0, 0],
        [1, 0, 0],
        [1, 1, 1],
    ],
    'M': [
        [1, 0, 1],
        [1, 1, 1],
        [1, 0, 1],
        [1, 0, 1],
        [1, 0, 1],
    ],
    'N': [
        [1, 0, 1],
        [1, 1, 1],
        [1, 1, 1],
        [1, 0, 1],
        [1, 0, 1],
    ],
    'O': [
        [0, 1, 0],
        [1, 0, 1],
        [1, 0, 1],
        [1, 0, 1],
        [0, 1, 0],
    ],
    'P': [
        [1, 1, 0],
        [1, 0, 1],
        [1, 1, 0],
        [1, 0, 0],
        [1, 0, 0],
    ],
    'Q': [
        [0, 1, 0],
        [1, 0, 1],
        [1, 0, 1],
        [1, 1, 0],
        [0, 1, 1],
    ],
    'R': [
        [1, 1, 0],
        [1, 0, 1],
        [1, 1, 0],
        [1, 0, 1],
        [1, 0, 1],
    ],
    'S': [
        [0, 1, 1],
        [1, 0, 0],
        [0, 1, 0],
        [0, 0, 1],
        [1, 1, 0],
    ],
    'T': [
        [1, 1, 1],
        [0, 1, 0],
        [0, 1, 0],
        [0, 1, 0],
        [0, 1, 0],
    ],
    'U': [
        [1, 0, 1],
        [1, 0, 1],
        [1, 0, 1],
        [1, 0, 1],
        [0, 1, 0],
    ],
    'V': [
        [1, 0, 1],
        [1, 0, 1],
        [1, 0, 1],
        [0, 1, 0],
        [0, 1, 0],
    ],
    'W': [
        [1, 0, 1],
        [1, 0, 1],
        [1, 0, 1],
        [1, 1, 1],
        [1, 0, 1],
    ],
    'X': [
        [1, 0, 1],
        [1, 0, 1],
        [0, 1, 0],
        [1, 0, 1],
        [1, 0, 1],
    ],
    'Y': [
        [1, 0, 1],
        [1, 0, 1],
        [0, 1, 0],
        [0, 1, 0],
        [0, 1, 0],
    ],
    'Z': [
        [1, 1, 1],
        [0, 0, 1],
        [0, 1, 0],
        [1, 0, 0],
        [1, 1, 1],
    ],
    ' ': [
        [0, 0, 0],
        [0, 0, 0],
        [0, 0, 0],
        [0, 0, 0],
        [0, 0, 0],
    ],
    '<': [
        [0, 0, 1],
        [0, 1, 0],
        [1, 0, 0],
        [0, 1, 0],
        [0, 0, 1],
    ],
    '>': [
        [1, 0, 0],
        [0, 1, 0],
        [0, 0, 1],
        [0, 1, 0],
        [1, 0, 0],
    ],
    '-': [
        [0, 0, 0],
        [0, 0, 0],
        [1, 1, 1],
        [0, 0, 0],
        [0, 0, 0],
    ],
    '.': [
        [0, 0, 0],
        [0, 0, 0],
        [0, 0, 0],
        [0, 0, 0],
        [1, 0, 0],
    ],
    ':': [
        [0, 0, 0],
        [1, 0, 0],
        [0, 0, 0],
        [1, 0, 0],
        [0, 0, 0],
    ],
    '0': [
        [1, 1, 1],
        [1, 0, 1],
        [1, 0, 1],
        [1, 0, 1],
        [1, 1, 1],
    ],
    '1': [
        [0, 1, 0],
        [1, 1, 0],
        [0, 1, 0],
        [0, 1, 0],
        [1, 1, 1],
    ],
    '2': [
        [1, 1, 0],
        [0, 0, 1],
        [0, 1, 0],
        [1, 0, 0],
        [1, 1, 1],
    ],
    '3': [
        [1, 1, 0],
        [0, 0, 1],
        [0, 1, 0],
        [0, 0, 1],
        [1, 1, 0],
    ],
    '4': [
        [1, 0, 1],
        [1, 0, 1],
        [1, 1, 1],
        [0, 0, 1],
        [0, 0, 1],
    ],
    '5': [
        [1, 1, 1],
        [1, 0, 0],
        [1, 1, 0],
        [0, 0, 1],
        [1, 1, 0],
    ],
    '6': [
        [0, 1, 1],
        [1, 0, 0],
        [1, 1, 1],
        [1, 0, 1],
        [1, 1, 1],
    ],
    '7': [
        [1, 1, 1],
        [0, 0, 1],
        [0, 1, 0],
        [0, 1, 0],
        [0, 1, 0],
    ],
    '8': [
        [1, 1, 1],
        [1, 0, 1],
        [1, 1, 1],
        [1, 0, 1],
        [1, 1, 1],
    ],
    '9': [
        [1, 1, 1],
        [1, 0, 1],
        [1, 1, 1],
        [0, 0, 1],
        [1, 1, 0],
    ],
}


class AsciiDisplayAdapter:
    """Adapter that renders the display as colored ASCII blocks in the terminal.
    
    Can operate in three modes:
    - Mirror mode: Shows ASCII in terminal AND sends to hardware
    - ASCII-only mode: Only shows in terminal (no hardware needed)
    - Disabled: Passthrough to hardware only
    """
    
    WIDTH = 64
    HEIGHT = 20
    DISPLAY_HEIGHT = 19  # Reserve last line for logging
    
    def __init__(self, enabled: bool = False, mirror_mode: bool = True):
        """Initialize ASCII display adapter.
        
        Args:
            enabled: Whether ASCII display is enabled
            mirror_mode: If True, also send to hardware; if False, ASCII-only
        """
        self.enabled = enabled
        self.mirror_mode = mirror_mode
        self.buffer = [[(0, 0, 0) for _ in range(self.WIDTH)] for _ in range(self.HEIGHT)]
        self.log_message = ""
        
        # Check if we're in a TTY
        if self.enabled:
            is_tty = sys.stdout.isatty()
            term = os.getenv('TERM', 'unknown')
            colorterm = os.getenv('COLORTERM', 'none')
            
            if not is_tty:
                print("WARNING: ASCII display mode requires a TTY terminal.", file=sys.stderr)
                print("ANSI color codes may not render correctly in this environment.", file=sys.stderr)
                print("Try running directly in a terminal (not through a pipe or IDE).", file=sys.stderr)
                print(file=sys.stderr)
            
            # Debug info
            print(f"ASCII Display initialized:", file=sys.stderr)
            print(f"  TTY: {is_tty}", file=sys.stderr)
            print(f"  TERM: {term}", file=sys.stderr)
            print(f"  COLORTERM: {colorterm}", file=sys.stderr)
            print(file=sys.stderr)
        
    def clear_screen(self):
        """Clear the terminal screen."""
        if self.enabled:
            # ANSI escape code to clear screen and move cursor to top
            sys.stdout.write('\033[2J\033[H')
            sys.stdout.flush()
    
    def set_pixel(self, x: int, y: int, color: Tuple[int, int, int]):
        """Set a pixel in the ASCII buffer.
        
        Args:
            x: X coordinate (0-63)
            y: Y coordinate (0-19)
            color: RGB tuple (r, g, b) where each value is 0-255
        """
        if 0 <= x < self.WIDTH and 0 <= y < self.HEIGHT:
            self.buffer[y][x] = color
    
    def set_pixel_hex(self, x: int, y: int, hex_color: str):
        """Set a pixel using hex color string.
        
        Args:
            x: X coordinate (0-63)
            y: Y coordinate (0-19)
            hex_color: Hex color string like "ff0000" or "#ff0000"
        """
        hex_color = hex_color.lstrip('#')
        r = int(hex_color[0:2], 16)
        g = int(hex_color[2:4], 16)
        b = int(hex_color[4:6], 16)
        self.set_pixel(x, y, (r, g, b))
    
    def clear(self, color: Tuple[int, int, int] = (0, 0, 0)):
        """Clear the buffer to a single color.
        
        Args:
            color: RGB tuple to fill buffer with
        """
        for y in range(self.HEIGHT):
            for x in range(self.WIDTH):
                self.buffer[y][x] = color
    
    def load_from_image(self, image_data: Union[str, bytes]):
        """Load pixel data from an image file or bytes.
        
        Args:
            image_data: Path to image file or raw bytes (should be 64x20)
        """
        from PIL import Image
        import io
        
        if isinstance(image_data, bytes):
            img = Image.open(io.BytesIO(image_data)).convert('RGB')
        else:
            img = Image.open(image_data).convert('RGB')
            
        pixels = img.load()
        if pixels is None:
            return
            
        width, height = img.size
        
        for y in range(min(height, self.HEIGHT)):
            for x in range(min(width, self.WIDTH)):
                px = pixels[x, y]
                if isinstance(px, tuple) and len(px) >= 3:
                    self.buffer[y][x] = (int(px[0]), int(px[1]), int(px[2]))
                elif isinstance(px, int):
                    self.buffer[y][x] = (px, px, px)
    
    def set_log_message(self, message: str):
        """Set the message to display on the reserved log line.
        
        Args:
            message: Message to display
        """
        self.log_message = message
    
    def render_text(self, text: str, x: int = 0, y: int = 7, color: Tuple[int, int, int] = (255, 255, 255)):
        """Render text to the buffer using simple bitmap font.
        
        Args:
            text: Text to render
            x: Starting X position
            y: Starting Y position  
            color: RGB color tuple
        """
        text_upper = text.upper()
        current_x = x
        
        # Debug: show what we're rendering
        missing_chars = set()
        
        for char in text_upper:
            if char not in SIMPLE_FONT:
                missing_chars.add(char)
                # Use a small square as fallback for unknown characters
                bitmap = [[1, 1], [1, 1]]
            else:
                bitmap = SIMPLE_FONT[char]
            
            char_width = len(bitmap[0]) if bitmap else 3
            
            # Render the character
            for row_idx, row in enumerate(bitmap):
                for col_idx, pixel in enumerate(row):
                    if pixel:
                        px = current_x + col_idx
                        py = y + row_idx
                        if 0 <= px < self.WIDTH and 0 <= py < self.HEIGHT:
                            self.buffer[py][px] = color
            
            # Move to next character position (char width + 1 pixel spacing)
            current_x += char_width + 1
            
            # Stop if we've run out of room
            if current_x >= self.WIDTH:
                break
        
        # Log missing characters for debugging
        if missing_chars and self.enabled:
            print(f"ASCII font missing characters: {sorted(missing_chars)}", file=sys.stderr)
    
    def render(self):
        """Render the ASCII display to terminal with colors."""
        if not self.enabled:
            return
        
        # Check if colors are supported
        use_colors = sys.stdout.isatty() or os.getenv('FORCE_COLOR') == '1'
        
        if use_colors:
            # Move cursor to home position (row 1, col 1)
            sys.stdout.write('\033[H')
            
            # Render display area (first 19 lines)
            for y in range(self.DISPLAY_HEIGHT):
                # Clear line and move to start
                sys.stdout.write('\033[2K\r')
                for x in range(self.WIDTH):
                    r, g, b = self.buffer[y][x]
                    # Use ANSI 24-bit color codes with full block character
                    # Using foreground color (38;2) with █ gives better results than background
                    sys.stdout.write(f'\033[38;2;{r};{g};{b}m█\033[0m')
                sys.stdout.write('\n')
            
            # Render log/command line (line 20)
            sys.stdout.write('\033[2K\r\033[0m')  # Clear line, reset colors
            log_line = self.log_message[:self.WIDTH] if self.log_message else ""
            sys.stdout.write(log_line)
        else:
            # Fallback: ASCII art representation without colors
            # Use different characters for brightness levels
            chars = ' .:-=+*#%@'
            for y in range(self.DISPLAY_HEIGHT):
                for x in range(self.WIDTH):
                    r, g, b = self.buffer[y][x]
                    brightness = (r + g + b) // 3
                    char_idx = min(len(chars) - 1, brightness * len(chars) // 256)
                    sys.stdout.write(chars[char_idx])
                sys.stdout.write('\n')
            
            # Log line
            log_line = self.log_message[:self.WIDTH] if self.log_message else ""
            sys.stdout.write(log_line + '\n')
        
        sys.stdout.flush()
    
    @staticmethod
    def rgb_to_ansi_color(r: int, g: int, b: int) -> str:
        """Convert RGB to ANSI 24-bit color escape code for background.
        
        Args:
            r: Red value (0-255)
            g: Green value (0-255)
            b: Blue value (0-255)
            
        Returns:
            ANSI escape code string
        """
        return f'\033[48;2;{r};{g};{b}m'
    
    @staticmethod
    def hex_to_rgb(hex_color: str) -> Tuple[int, int, int]:
        """Convert hex color to RGB tuple.
        
        Args:
            hex_color: Hex color string like "ff0000" or "#ff0000"
            
        Returns:
            RGB tuple (r, g, b)
        """
        hex_color = hex_color.lstrip('#')
        return (
            int(hex_color[0:2], 16),
            int(hex_color[2:4], 16),
            int(hex_color[4:6], 16)
        )
