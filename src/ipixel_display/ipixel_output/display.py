"""
Display controller for Yeezer LED signs.
Handles rendering, scrolling, and Bluetooth communication.
"""

import asyncio
import sys
import re
from io import BytesIO
from typing import List, Tuple, Optional, Union, Sequence
from PIL import Image
from bleak import BleakClient

from pypixelcolor.commands.send_image import send_image_hex
from pypixelcolor.lib.device_info import DeviceInfo

from .bitmap_font import load_font_from_spritesheet, render_text, get_text_width
from .parser import parse_colored_text, strip_tags

# Device Constants
DEVICE_ADDRESS = "BAA8146C-60CD-D883-1D72-46FA34E210AE"
WRITE_CHAR = "0000fa02-0000-1000-8000-00805f9b34fb"
NOTIFY_CHAR = "0000fa03-0000-1000-8000-00805f9b34fb"

WIDTH = 64
HEIGHT = 20

# Colors
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)

DEVICE_INFO = DeviceInfo(
    device_type=5,
    mcu_version="15.20",
    wifi_version="1.05",
    width=WIDTH,
    height=HEIGHT,
    has_wifi=False,
    password_flag=255,
    led_type=0
)

# Parse [left]content[/left] and [right]content[/right] tags
SECTION_PATTERN = re.compile(r'\[/?(?:left|right)\]')


def make_power_command(on: bool) -> bytes:
    return bytes([0x05, 0x00, 0x07, 0x01, 0x01 if on else 0x00])


def make_brightness_command(brightness: int) -> bytes:
    brightness = max(1, min(100, brightness))
    return bytes([0x05, 0x00, 0x04, 0x80, brightness])


async def send_chunked(client: BleakClient, data: bytes, chunk_size: int = 20):
    for i in range(0, len(data), chunk_size):
        chunk = data[i:i+chunk_size]
        await client.write_gatt_char(WRITE_CHAR, chunk, response=False)
        await asyncio.sleep(0.001)


async def send_image(client: BleakClient, img: Image.Image):
    output = BytesIO()
    img.save(output, format='BMP')
    bmp_data = output.getvalue()

    hex_string = bmp_data.hex()
    send_plan = send_image_hex(
        hex_string=hex_string,
        file_extension=".bmp",
        resize_method="crop",
        device_info=DEVICE_INFO
    )

    for window in send_plan.windows:
        await send_chunked(client, window.data, chunk_size=20)
        await asyncio.sleep(0.01)


def parse_sections(text: str) -> tuple[str, str, str]:
    """Parse text into left, middle, and right sections.

    Supports [left]content[/left] and [right]content[/right] tags.
    Left and right sections are static, middle section may scroll.

    Returns:
        (left_content, middle_content, right_content)
    """
    import re

    # Find the first [left]...[/left] block
    left_match = re.search(r'\[left\](.*?)\[/left\]', text)
    left_content = left_match.group(1) if left_match else ""

    # Remove the left block from text for right parsing
    text_without_left = re.sub(r'\[left\].*?\[/left\]', '', text, count=1)

    # Find the first [right]...[/right] block
    right_match = re.search(r'\[right\](.*?)\[/right\]', text_without_left)
    right_content = right_match.group(1) if right_match else ""

    # Remove both left and right blocks from middle content
    middle_content = re.sub(r'\[left\].*?\[/left\]', '', text)
    middle_content = re.sub(r'\[right\].*?\[/right\]', '', middle_content).strip()

    return left_content, middle_content, right_content


class Line:
    """Represents a single line of text on the display."""

    def __init__(self, text: str, y_pos: int, default_color: tuple = WHITE, force_scroll: bool = False):
        self.y_pos = y_pos
        self.default_color = default_color
        self.font_map = load_font_from_spritesheet()

        # Parse into sections
        self.left_raw, self.middle_raw, self.right_raw = parse_sections(text)

        # Parse left segments (static)
        self.left_segments = parse_colored_text(self.left_raw, default_color) if self.left_raw else []
        self.left_clean = strip_tags(self.left_raw) if self.left_raw else ""
        self.left_width = get_text_width(self.left_clean, self.font_map) if self.left_clean else 0

        # Parse middle segments (may scroll)
        self.middle_segments = parse_colored_text(self.middle_raw, default_color) if self.middle_raw else []
        self.middle_clean = strip_tags(self.middle_raw) if self.middle_raw else ""
        self.middle_width = get_text_width(self.middle_clean, self.font_map) if self.middle_clean else 0

        # Parse right segments (static)
        self.right_segments = parse_colored_text(self.right_raw, default_color) if self.right_raw else []
        self.right_clean = strip_tags(self.right_raw) if self.right_raw else ""
        self.right_width = get_text_width(self.right_clean, self.font_map) if self.right_clean else 0

        # Calculate layout
        self.left_x = 0
        self.right_x = WIDTH - self.right_width
        self.middle_x = self.left_x + self.left_width + (1 if self.left_width > 0 and self.middle_width > 0 else 0)
        available_middle_width = self.right_x - self.middle_x - (1 if self.right_width > 0 else 0)

        text_too_long = len(self.middle_clean) > 10
        self.is_scrolling = force_scroll or (text_too_long and self.middle_width > available_middle_width)
        
        if self.is_scrolling:
            self.max_char_offset = len(self.middle_clean)
        else:
            self.max_char_offset = 0

    def render(self, img: Image.Image, frame: int):
        """Render this line onto the image."""
        print(f"Debug: Rendering line at y={self.y_pos}, left_segments={len(self.left_segments)}, right_segments={len(self.right_segments)}", file=__import__("sys").stderr)
        x = self.left_x
        for text, color in self.left_segments:
            print(f"Debug: Rendering left text '{text}' with color {color}", file=__import__("sys").stderr)
            x = render_text(img, text, x, self.y_pos, color, self.font_map)

        x = self.right_x
        for text, color in self.right_segments:
            x = render_text(img, text, x, self.y_pos, color, self.font_map)

        if not self.is_scrolling:
            x = self.middle_x
            for text, color in self.middle_segments:
                x = render_text(img, text, x, self.y_pos, color, self.font_map)
        else:
            char_offset = frame % (self.max_char_offset + 1)
            
            if char_offset < len(self.middle_clean):
                sliced_text = self.middle_clean[char_offset:]
                
                if sliced_text:
                    color = self.middle_segments[0][1] if self.middle_segments else self.default_color
                    x = self.middle_x
                    render_text(img, sliced_text, x, self.y_pos, color, self.font_map)


class DisplayState:
    """Thread-safe container for display content."""
    def __init__(self, initial_data: Optional[Sequence[Union[str, dict]]] = None):
        self._raw_data = list(initial_data) if initial_data else []
        self._lines: List[Line] = []
        self._needs_rebuild = True
        self._lock = asyncio.Lock()
        
    async def update(self, new_data: Sequence[Union[str, dict]]):
        """Update the content to be displayed."""
        print(f"Debug: DisplayState.update called with {len(new_data)} items", file=__import__("sys").stderr)
        async with self._lock:
            self._raw_data = list(new_data)
            self._needs_rebuild = True
            print(f"Debug: DisplayState._raw_data now has {len(self._raw_data)} items", file=__import__("sys").stderr)
            
    async def get_lines(self) -> List[Line]:
        """Get the current list of Line objects, rebuilding if necessary."""
        async with self._lock:
            print(f"Debug: get_lines called, _needs_rebuild={self._needs_rebuild}, current _lines count={len(self._lines)}", file=__import__("sys").stderr)
            if self._needs_rebuild:
                self._rebuild_lines()
                self._needs_rebuild = False
                print(f"Debug: After rebuild, _lines count={len(self._lines)}", file=__import__("sys").stderr)
            return self._lines

    def _rebuild_lines(self):
        print(f"Debug: _rebuild_lines called with {len(self._raw_data)} raw data items, current _lines: {len(self._lines) if hasattr(self, '_lines') else 'None'}", file=__import__("sys").stderr)
        for i, item in enumerate(self._raw_data):
            print(f"Debug: Raw data item {i}: {item}", file=__import__("sys").stderr)

        print(f"Debug: About to reset self._lines", file=__import__("sys").stderr)
        self._lines = []
        data = self._raw_data

        y_positions = [0]
        if len(data) == 2:
            y_positions = [0, 10]
        elif len(data) == 3:
            y_positions = [0, 7, 14]
        elif len(data) == 5:
            y_positions = [0, 7, 14, 21, 28]
        elif len(data) > 5:
            y_positions = [0, 7, 14]
            data = data[:3]

        print(f"Debug: Processing {len(data)} data items with y_positions: {y_positions}", file=__import__("sys").stderr)
            
        for i, item in enumerate(data):
            text = ""
            color = WHITE
            scroll = False
            y_offset = 0

            if isinstance(item, str):
                text = item
            elif isinstance(item, dict):
                text = item.get("text", "")
                scroll = item.get("scroll", False)
                y_offset = item.get("y_offset", 0)

            print(f"Debug: Creating Line {i} with text='{text}' at y={y_positions[i] + y_offset}", file=__import__("sys").stderr)
            try:
                line = Line(text, y_positions[i] + y_offset, default_color=color, force_scroll=scroll)
                self._lines.append(line)
                print(f"Debug: Line {i} created and appended successfully, _lines now has {len(self._lines)} items", file=__import__("sys").stderr)
            except Exception as e:
                print(f"Debug: Failed to create Line {i}: {e}", file=__import__("sys").stderr)

        print(f"Debug: _rebuild_lines completed, final _lines count: {len(self._lines)}", file=__import__("sys").stderr)
        
        self._needs_rebuild = False


def render_terminal_display(img: Image.Image) -> str:
    rgb_img = img.convert('RGB')
    output = []
    
    output.append("┌" + "─" * 64 + "┐")
    
    for y in range(HEIGHT):
        row = "│"
        for x in range(WIDTH):
            pixel_data = rgb_img.getpixel((x, y))
            if not isinstance(pixel_data, tuple) or len(pixel_data) < 3:
                r, g, b = 0, 0, 0
            else:
                r, g, b = pixel_data[0], pixel_data[1], pixel_data[2]
            
            if r == 0 and g == 0 and b == 0:
                row += " "
            else:
                row += f"\033[38;2;{r};{g};{b}m█\033[0m"
        row += "│"
        output.append(row)
    
    output.append("└" + "─" * 64 + "┘")
    
    return "\n".join(output)


async def display_loop(
    content_source: Union[Sequence[Union[str, dict]], DisplayState],
    brightness: int = 80,
    device_address: str = DEVICE_ADDRESS,
    duration: Optional[int] = None,
    verbose: bool = False,
    terminal_only: bool = False,
    frame_delay: float = 0.5
):
    """Sends individual frames continuously to the device."""
    if isinstance(content_source, DisplayState):
        state = content_source
    else:
        state = DisplayState(content_source)

    client = None
    
    if not terminal_only:
        if verbose:
            print(f"Connecting to {device_address}...", file=sys.stderr)

        try:
            client = BleakClient(device_address, timeout=20.0)
            await client.connect()
            
            if verbose:
                print("Connected!", file=sys.stderr)

            await client.write_gatt_char(WRITE_CHAR, make_power_command(True), response=False)
            await asyncio.sleep(0.5)
            await client.write_gatt_char(WRITE_CHAR, make_brightness_command(brightness), response=False)
            await asyncio.sleep(0.5)

        except Exception as e:
            if verbose:
                print(f"Warning: Could not connect to device: {e}", file=sys.stderr)
                print("Running in terminal-only mode...", file=sys.stderr)
            terminal_only = True

    if verbose:
        print("Starting frame-by-frame display...", file=sys.stderr)
        print("Press Ctrl+C to stop...", file=sys.stderr)

    frame_counter = 0
    pixels_per_frame = 1
    
    try:
        while True:
            try:
                lines = await state.get_lines()
                img = Image.new('RGB', (WIDTH, HEIGHT), color=BLACK)

                if verbose:
                    print(f"Processing {len(lines)} lines", file=sys.stderr)
                for i, line in enumerate(lines):
                    if verbose:
                        print(f"Rendering line {i}: left='{line.left_clean}', middle='{line.middle_clean}', right='{line.right_clean}'", file=sys.stderr)
                    line.render(img, frame_counter)

                if verbose:
                    # Check if image has any non-black pixels
                    pixels = list(img.getdata())
                    non_black = sum(1 for p in pixels if p != (0, 0, 0))
                    print(f"Image has {non_black} non-black pixels out of {len(pixels)} total", file=sys.stderr)

                if terminal_only:
                    # Simple text fallback for terminal mode
                    lines = await state.get_lines()
                    print("\033[H\033[J", end="")
                    print("┌" + "─" * 64 + "┐")
                    for i, line in enumerate(lines[:3]):  # Show first 3 lines
                        # Simple text rendering
                        text = line.left_clean + line.middle_clean + line.right_clean
                        if text.strip():
                            print(f"│{text[:60]:<60}│")  # Truncate to fit
                        else:
                            print("│" + " " * 60 + "│")
                    for i in range(3 - len(lines)):
                        print("│" + " " * 60 + "│")
                    print("└" + "─" * 64 + "┘")
                else:
                    if not verbose:
                        print("\033[H\033[J", end="")
                        print(render_terminal_display(img))

                if client:
                    await send_image(client, img)
                    await asyncio.sleep(frame_delay)
                else:
                    await asyncio.sleep(frame_delay)

                frame_counter += pixels_per_frame
                if frame_counter > 1000000:
                    frame_counter = 0

            except Exception as e:
                if verbose:
                    print(f"Error sending frame: {e}", file=sys.stderr)
                await asyncio.sleep(1)

    except KeyboardInterrupt:
        if verbose:
            print("\nStopped.", file=sys.stderr)
    finally:
        if client and client.is_connected:
            await client.disconnect()


def display_text(text_lines: Sequence[str], **kwargs):
    """Convenience wrapper for simple text lists."""
    asyncio.run(display_loop(text_lines, **kwargs))


def display_rows(rows_config: Sequence[dict], **kwargs):
    """Convenience wrapper for detailed row config."""
    asyncio.run(display_loop(rows_config, **kwargs))
