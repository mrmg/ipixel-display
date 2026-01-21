"""Shared display utilities for iPIXEL apps - font rendering and responsive interactions."""

import asyncio
import tempfile
from pathlib import Path
from typing import Optional
from PIL import Image

from .websocket_client import WebSocketDisplayClient
from .input_handler import AsyncKeyboardInput


# Display dimensions
WIDTH = 64
HEIGHT = 20

# Bitmap font constants
CHAR_WIDTH = 3
CHAR_HEIGHT = 5
CHAR_SPACING = 1


def load_font_map() -> dict:
    """Load the bitmap font from font_spritesheet.png.

    Returns a dictionary mapping characters to their 5x3 bitmap representations.
    """
    current_dir = Path(__file__).parent
    spritesheet_path = current_dir / "font_spritesheet.png"

    if not spritesheet_path.exists():
        ipixel_output_dir = Path(__file__).resolve().parents[1] / "ipixel_output" / "src" / "ipixel_output"
        spritesheet_path = ipixel_output_dir / "font_spritesheet.png"

    if not spritesheet_path.exists():
        raise FileNotFoundError(f"Font spritesheet not found at {spritesheet_path}")

    img = Image.open(spritesheet_path)
    pixels = img.load()

    font_map = {}

    chars_row1 = "1234567890ABCDEFGHIJK</%"
    chars_row2 = "LMNOPQRSTUVWXYZ:,.!?&>\\-"

    all_chars = [
        (chars_row1, 0),
        (chars_row2, 5)
    ]

    for chars, start_y in all_chars:
        for i, char in enumerate(chars):
            bitmap = []
            x_offset = i * CHAR_WIDTH

            for y in range(CHAR_HEIGHT):
                row = []
                for x in range(CHAR_WIDTH):
                    try:
                        px = pixels[x_offset + x, start_y + y]
                        if isinstance(px, int):
                            is_on = px > 0
                        elif isinstance(px, (tuple, list)):
                            is_on = px[0] > 0 or px[1] > 0 or px[2] > 0
                        else:
                            is_on = False
                    except IndexError:
                        is_on = False
                    row.append(1 if is_on else 0)
                bitmap.append(row)

            font_map[char] = bitmap

    # Space character
    font_map[' '] = [[0, 0, 0] for _ in range(CHAR_HEIGHT)]

    return font_map


def get_text_width(text: str, font_map: dict) -> int:
    """Calculate the pixel width of text when rendered with the bitmap font."""
    if len(text) == 0:
        return 0

    text_upper = text.upper()
    total_width = 0
    for i, char in enumerate(text_upper):
        if char not in font_map:
            char = '?'
        bitmap = font_map[char]
        char_width = len(bitmap[0]) if bitmap else CHAR_WIDTH
        total_width += char_width
        if i < len(text_upper) - 1:
            next_char = text_upper[i + 1]
            if char not in {':', ' '} and next_char not in {':', ' '}:
                total_width += CHAR_SPACING

    return total_width


def render_text(img: Image.Image, text: str, x: int, y: int, color: tuple, font_map: dict) -> int:
    """Render text onto a PIL Image using the bitmap font.

    Args:
        img: PIL Image to render onto
        text: Text to render (will be uppercased)
        x: Starting x coordinate
        y: Starting y coordinate
        color: RGB tuple for text color
        font_map: Font map from load_font_map()

    Returns:
        Final x position after rendering (for chaining renders)
    """
    pixels = img.load()
    current_x = x
    text_upper = text.upper()

    for i, char in enumerate(text_upper):
        if char not in font_map:
            char = '?'

        bitmap = font_map[char]
        char_width = len(bitmap[0]) if bitmap else CHAR_WIDTH

        if current_x > img.width:
            break

        for row_idx, row in enumerate(bitmap):
            for col_idx, pixel in enumerate(row):
                if pixel:
                    px = current_x + col_idx
                    py = y + row_idx
                    if 0 <= px < img.width and 0 <= py < img.height:
                        pixels[px, py] = color

        if i < len(text_upper) - 1:
            next_char = text_upper[i + 1]
            if char not in {':', ' '} and next_char not in {':', ' '}:
                current_x += CHAR_SPACING
        current_x += char_width

    return current_x


def hex_to_rgb(hex_color: str) -> tuple:
    """Convert hex color string to RGB tuple."""
    hex_color = hex_color.lstrip('#')
    return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))


async def show_loading_screen(client: WebSocketDisplayClient, app_name: str, font_map: Optional[dict] = None):
    """Show an immediate loading screen with the app name.

    This provides instant feedback when launching an app, showing "{app_name}"
    centered on the display. This should be called BEFORE any data fetching.

    Args:
        client: WebSocket client to send image to
        app_name: Name of the app (e.g., "Weather", "Trains", "Football")
        font_map: Optional pre-loaded font map (will load if not provided)
    """
    if font_map is None:
        font_map = load_font_map()

    # Create black background
    img = Image.new('RGB', (WIDTH, HEIGHT), color=(0, 0, 0))

    # Render "{app_name}" centered
    loading_text = app_name
    text_width = get_text_width(loading_text, font_map)

    # Center horizontally, and vertically
    x = (WIDTH - text_width) // 2
    y = (HEIGHT - CHAR_HEIGHT) // 2

    # White text
    render_text(img, loading_text, x, y, (255, 255, 255), font_map)

    # Send to display
    with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as tmp:
        img.save(tmp.name)
        tmp_path = tmp.name

    try:
        await client.send_image(tmp_path)
    finally:
        import os
        os.unlink(tmp_path)


async def responsive_wait(
    keyboard: Optional[AsyncKeyboardInput],
    duration: float,
    check_interval: float = 0.05,
    running_flag: Optional[object] = None
) -> bool:
    """Wait for a duration while checking for quit signal every 50ms (ultra-responsive).

    This is the key to making apps feel responsive - checking for 'q' key frequently.
    Based on quiz_game.py's pattern which has the best quit response time.

    Args:
        keyboard: Keyboard input handler (None if running headless)
        duration: How long to wait in seconds
        check_interval: How often to check for quit (default 50ms like quiz_game)
        running_flag: Optional object with 'running' attribute to check

    Returns:
        True if completed normally, False if quit was pressed
    """
    elapsed = 0.0

    while elapsed < duration:
        # Check running flag if provided
        if running_flag is not None and hasattr(running_flag, 'running'):
            if not running_flag.running:
                return False

        # Check for quit key
        if keyboard:
            key = keyboard.get_key()
            if key == 'QUIT':
                if running_flag is not None and hasattr(running_flag, 'running'):
                    running_flag.running = False
                return False

        # Wait briefly before next check
        await asyncio.sleep(check_interval)
        elapsed += check_interval

    return True


async def run_subprocess_async(cmd: list, timeout: float = 10.0) -> tuple[int, str, str]:
    """Run a subprocess command asynchronously without blocking the event loop.

    This prevents slow network calls from freezing the entire app, allowing
    quit detection to remain responsive even during data fetching.

    Args:
        cmd: Command and arguments as list
        timeout: Maximum time to wait in seconds

    Returns:
        Tuple of (return_code, stdout, stderr)
    """
    import subprocess

    def _run():
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout
        )
        return result.returncode, result.stdout, result.stderr

    try:
        # Run in thread pool to avoid blocking event loop
        return await asyncio.to_thread(_run)
    except Exception as e:
        return -1, "", str(e)
