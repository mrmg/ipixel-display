import asyncio
import sys
import tempfile
import os
import json
from typing import Dict, List, Optional
from pathlib import Path

from PIL import Image

from .websocket_client import WebSocketDisplayClient
from .input_handler import AsyncKeyboardInput
from .display_utils import show_loading_screen, responsive_wait, run_subprocess_async
from .train_times.api import fetch_departures
from .train_times.formatter import format_departures, get_predefined_template

# Display dimensions
WIDTH = 64
HEIGHT = 20

# Bitmap font constants
CHAR_WIDTH = 3
CHAR_HEIGHT = 5
CHAR_SPACING = 1

COLOR_HEX = {
    "white": "ffffff",
    "amber": "ffbf00",
    "red": "ff0000",
    "green": "00ff00",
    "blue": "0000ff",
    "cyan": "00ffff",
}

# Predefined routes: (from_code, to_code, display_name)
PREDEFINED_ROUTES = [
    ("TWY", "PAD", "TWY-PAD"),
    ("PAD", "TWY", "PAD-TWY"),
    ("WAT", "NEM", "WAT-NEM"),
    ("NEM", "WAT", "NEM-WAT"),
    ("TWY", "BDS", "TWY-BDS"),
    ("BDS", "TWY", "BDS-TWY"),
]


def load_font_map() -> dict:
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

    font_map[' '] = [[0, 0] for _ in range(CHAR_HEIGHT)]

    return font_map


def get_text_width(text: str, font_map: dict) -> int:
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
    hex_color = hex_color.lstrip('#')
    return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))


def get_status_info(status: str, etd: str, dep: Optional[Dict] = None) -> tuple:
    """Get status display info.
    
    Returns: (color_name, status_text)
    - Cancelled: "CN" in red
    - Delayed: delay minutes (e.g. "05") in red (always 2 digits)
    - On time: "OK" in green
    """
    # Check if we have the departure dict with structured data
    if dep:
        if dep.get("is_cancelled"):
            return "red", "CN"
        
        delay_mins = dep.get("delay_minutes", 0)
        if delay_mins > 0:
            # Show delay in minutes (2 digits, zero-padded, max 99)
            delay_str = f"{min(delay_mins, 99):02d}"
            return "red", delay_str
    
    # Fallback to string parsing
    status_lower = status.lower() if status else ""

    if "cancelled" in status_lower or "canceled" in status_lower:
        return "red", "CN"

    if "delayed" in status_lower or "exp:" in status_lower or (etd and etd != "On time"):
        # Try to extract delay minutes from status or etd
        # If we can't determine, show "??"
        return "red", "??"

    return "green", "OK"


def truncate_text_to_width(text: str, font_map: dict, max_width: int) -> str:
    """Truncate text to fit within max_width pixels.
    
    Simply trims characters from the end - doesn't waste space with "..."
    """
    text_upper = text.upper()
    if get_text_width(text_upper, font_map) <= max_width:
        return text_upper
    
    # Trim characters until it fits
    trimmed = text_upper
    while trimmed and get_text_width(trimmed, font_map) > max_width:
        trimmed = trimmed[:-1]
    
    return trimmed


def scroll_window_text(text: str, offset: int, window_chars: int = 18) -> str:
    if len(text) <= window_chars:
        return text
    padded = text + (" " * window_chars)
    total = len(padded)
    start = offset % total
    looped = padded + padded
    return looped[start:start + window_chars]


def _render_summary(img: Image.Image, dep: Dict, y: int, font_map: dict):
    time_str = dep.get("std") or dep.get("etd") or "--:--"
    destination = dep.get("destination") or dep.get("destination_name") or dep.get("to") or dep.get("to_code") or ""
    destination = destination.upper()

    status_color_name, status_compact = get_status_info(dep.get("status", ""), dep.get("etd", ""), dep)
    status_text = status_compact.upper()
    status_width = get_text_width(status_text, font_map)

    time_color = hex_to_rgb(COLOR_HEX.get("white", "ffffff"))
    destination_color = hex_to_rgb(COLOR_HEX.get("amber", "ffbf00"))
    status_color = hex_to_rgb(COLOR_HEX.get(status_color_name, "00ff00"))

    x = 0
    x = render_text(img, time_str, x, y, time_color, font_map)
    x += 2

    available_for_destination = max(0, WIDTH - status_width - 2 - x)
    destination_text = destination[:10] if len(destination) > 10 else destination
    destination_text = truncate_text_to_width(destination_text, font_map, available_for_destination)
    render_text(img, destination_text, x, y, destination_color, font_map)

    status_x = max(x + 2, WIDTH - status_width)
    render_text(img, status_text, status_x, y, status_color, font_map)


def create_train_display_image(
    departures: List[Dict],
    from_station: str,
    to_station: str,
    *,
    calling_text: str | None = None,
    scroll_offset: int = 0,
    scroll_window: int = 18,
    y_offset: int = 0,
) -> Image.Image:
    img = Image.new('RGB', (WIDTH, HEIGHT), color=(0, 0, 0))
    try:
        font_map = load_font_map()
    except FileNotFoundError:
        return img

    summary1_y = 0 + y_offset
    calling_y = 7 + y_offset
    summary2_y = 14 + y_offset

    if departures:
        _render_summary(img, departures[0], summary1_y, font_map)

        calling_raw = calling_text or ""
        if not calling_raw:
            first_dep = departures[0]
            if isinstance(first_dep.get("calling_at"), list):
                calling_raw = ", ".join(first_dep.get("calling_at", []))
            elif first_dep.get("calling_at_str"):
                calling_raw = first_dep.get("calling_at_str", "")
            calling_raw = f"CALLING AT: {calling_raw}".upper() if calling_raw else f"{from_station.upper()} TO {to_station.upper()}"

        base_calling_text = calling_raw
        scrolling_text = scroll_window_text(base_calling_text, scroll_offset, scroll_window)
        render_text(img, scrolling_text, 0, calling_y, hex_to_rgb(COLOR_HEX.get("amber", "ffbf00")), font_map)

        if len(departures) > 1:
            _render_summary(img, departures[1], summary2_y, font_map)
    else:
        render_text(img, "NO TRAINS", 0, 7 + y_offset, hex_to_rgb(COLOR_HEX.get("red", "ff0000")), font_map)

    return img


async def get_train_departures(from_station: str, to_station: str, num_trains: int = 3) -> List[Dict]:
    """Fetch train departures asynchronously without blocking the event loop."""
    try:
        # Fetch departures using the local API
        departures = await asyncio.to_thread(
            fetch_departures,
            from_station,
            to_station,
            num_services=num_trains,
            force_refresh=True
        )
        return departures or []
    except Exception as e:
        print(f"Error fetching train times: {e}", file=sys.stderr)
        return []


async def get_train_display_text(from_station: str, to_station: str, num_trains: int = 3) -> str:
    """Fetch train display text asynchronously without blocking the event loop."""
    try:
        # Fetch departures and format
        departures = await asyncio.to_thread(
            fetch_departures,
            from_station,
            to_station,
            num_services=num_trains,
            force_refresh=True
        )
        if departures:
            template = get_predefined_template("led-legacy-duo")
            if template:
                return format_departures(departures, template)
        return "No trains"
    except Exception as e:
        return f"Error: {e}"


def _build_calling_text_from_dep(dep: Dict, fallback: str) -> str:
    calling_raw = ""
    if isinstance(dep.get("calling_at"), list):
        calling_raw = ", ".join(dep.get("calling_at", []))
    elif dep.get("calling_at_str"):
        calling_raw = dep.get("calling_at_str", "")
    if calling_raw:
        return f"CALLING AT: {calling_raw}".upper()
    return fallback


def _render_transition_frame(
    old_deps: List[Dict],
    new_deps: List[Dict],
    old_calling: str,
    new_calling1: str,
    new_calling2: str,
    offset: int,
    scroll_window: int,
    font_map: dict,
) -> Image.Image:
    img = Image.new('RGB', (WIDTH, HEIGHT), color=(0, 0, 0))

    positions = [0 + offset, 7 + offset, 14 + offset, 21 + offset, 28 + offset]
    entries = []
    if old_deps:
        entries.append(("summary", old_deps[0], positions[0]))
        entries.append(("calling", old_calling, positions[1]))
    if new_deps:
        entries.append(("summary", new_deps[0], positions[2]))
        entries.append(("calling", new_calling1, positions[3]))
        if len(new_deps) > 1:
            entries.append(("summary", new_deps[1], positions[4]))

    for kind, payload, y in entries:
        if y < -5 or y > HEIGHT + 5:
            continue
        if kind == "summary":
            _render_summary(img, payload, y, font_map)
        else:
            render_text(img, payload, 0, y, hex_to_rgb(COLOR_HEX.get("amber", "ffbf00")), font_map)

    return img


CUSTOM_ROUTE_INDEX = len(PREDEFINED_ROUTES)


def format_custom_route_display(route_input: str) -> str:
    padded = (route_input[:6]).ljust(6, "_")
    return f"{padded[:3]}-{padded[3:]}"


def parse_custom_route(route_input: str) -> Optional[tuple[str, str]]:
    if len(route_input) < 6:
        return None
    return route_input[:3], route_input[3:6]


class TrainsApp:
    def __init__(self, client: WebSocketDisplayClient, verbose: bool = False):
        self.client = client
        self.verbose = verbose
        self.running = False
        self.route_index = 0
        self.in_route_selection = True
        self.custom_route_input = ""

    async def display_once(
        self,
        from_station: str,
        to_station: str,
        departures: Optional[List[Dict]] = None,
        keyboard: Optional[AsyncKeyboardInput] = None,
        duration: float = 60.0,
        interrupt_check = None
    ) -> int:
        """
        Display train departures once with scrolling animation.
        
        Args:
            from_station: Origin station code (e.g., "PAD")
            to_station: Destination station code (e.g., "TWY")
            departures: List of departure dicts. If None, fetches fresh data.
            keyboard: Optional keyboard input handler for interrupt checking.
            duration: How long to display in seconds (default: 60)
            interrupt_check: Optional callable that returns True if should interrupt
        
        Returns:
            Actual duration displayed in seconds.
        """
        if departures is None:
            departures = await get_train_departures(from_station, to_station, num_trains=3)
        
        if not departures:
            await self.client.send_text(
                "No trains",
                animation=0,
                speed=0,
                font="CUSONG",
                color="ff0000"
            )
            if keyboard:
                for i in range(int(duration * 10)):
                    if keyboard.get_key() == "QUIT":
                        self.running = False
                        return int(duration)
                    if interrupt_check and interrupt_check():
                        return int(i * 0.1)
                    await asyncio.sleep(0.1)
            else:
                await asyncio.sleep(duration)
            return int(duration)
        
        base_calling_text = _build_calling_text_from_dep(
            departures[0],
            f"{from_station.upper()} TO {to_station.upper()}"
        )
        scroll_window = 18
        scroll_len = len(base_calling_text) + scroll_window
        scroll_frames = scroll_len if scroll_len > scroll_window else 1
        scroll_offset = 0
        
        frame_sleep = 0.2
        elapsed = 0.0
        
        while elapsed < duration:
            img = create_train_display_image(
                departures,
                from_station,
                to_station,
                calling_text=base_calling_text,
                scroll_offset=scroll_offset if scroll_frames > 1 else 0,
                scroll_window=scroll_window,
            )
            
            with tempfile.NamedTemporaryFile(suffix=".bmp", delete=False) as tmp:
                img.save(tmp.name, format='BMP')
                tmp_path = tmp.name
            
            try:
                await self.client.send_image(tmp_path)
            finally:
                try:
                    os.unlink(tmp_path)
                except FileNotFoundError:
                    pass
            
            if keyboard and keyboard.get_key() == "QUIT":
                self.running = False
                return int(elapsed)

            if interrupt_check and interrupt_check():
                return int(elapsed)

            scroll_offset = (scroll_offset + 1) % (scroll_frames if scroll_frames > 1 else 1)
            await asyncio.sleep(frame_sleep)
            elapsed += frame_sleep
        
        return int(elapsed)

    async def run(self, keyboard: AsyncKeyboardInput):
        self.running = True
        self.in_route_selection = True
        self.route_index = 0

        try:
            # Show loading screen IMMEDIATELY before any data operations
            await show_loading_screen(self.client, "Trains")
            await asyncio.sleep(0.5)

            while self.running:
                if self.in_route_selection:
                    await self.show_route_selection(keyboard)
                else:
                    await self.show_train_departures(keyboard)

        except KeyboardInterrupt:
            pass
        finally:
            self.running = False

    async def show_route_selection(self, keyboard: AsyncKeyboardInput):
        while self.running and self.in_route_selection:
            is_custom = self.route_index == CUSTOM_ROUTE_INDEX
            if is_custom:
                display_name = format_custom_route_display(self.custom_route_input)
            else:
                route = PREDEFINED_ROUTES[self.route_index]
                _, _, display_name = route

            await self.client.send_text(
                display_name,
                animation=0,
                speed=0,
                font="CUSONG",
                color="00ffff"
            )

            for _ in range(50):
                if not self.running:
                    return

                key = keyboard.get_key()

                if key == "RIGHT":
                    self.route_index = (self.route_index + 1) % (len(PREDEFINED_ROUTES) + 1)
                    self.custom_route_input = ""
                    break
                elif key == "LEFT":
                    self.route_index = (self.route_index - 1) % (len(PREDEFINED_ROUTES) + 1)
                    self.custom_route_input = ""
                    break
                elif key == "ENTER":
                    if is_custom:
                        parsed = parse_custom_route(self.custom_route_input)
                        if parsed is None:
                            break
                    self.in_route_selection = False
                    return
                elif key in {"DOWN", "UP"}:
                    return
                elif key == "QUIT":
                    self.running = False
                    return
                elif key and len(key) == 1 and key.isalnum() and is_custom:
                    if len(self.custom_route_input) < 6:
                        self.custom_route_input += key
                        display_name = format_custom_route_display(self.custom_route_input)
                        await self.client.send_text(
                            display_name,
                            animation=0,
                            speed=0,
                            font="CUSONG",
                            color="00ffff"
                        )
                        continue

                await asyncio.sleep(0.1)

    def _current_route_codes(self) -> tuple[str, str, str]:
        if self.route_index == CUSTOM_ROUTE_INDEX:
            parsed = parse_custom_route(self.custom_route_input)
            display = format_custom_route_display(self.custom_route_input)
            if parsed:
                return parsed[0], parsed[1], display
            return "", "", display
        from_code, to_code, name = PREDEFINED_ROUTES[self.route_index]
        return from_code, to_code, name

    async def show_train_departures(self, keyboard: AsyncKeyboardInput):
        last_departures: List[Dict] = []
        last_first_time: Optional[str] = None
        last_calling_text = ""

        scroll_window = 18
        refresh_interval = 60.0
        frame_sleep = 0.2

        next_refresh = asyncio.get_event_loop().time()
        scroll_offset = 0

        while self.running and (not self.in_route_selection):
            key = keyboard.get_key()
            if key == "QUIT":
                self.in_route_selection = True
                return
            if key == "LEFT":
                self.route_index = (self.route_index - 1) % (len(PREDEFINED_ROUTES) + 1)
                self.custom_route_input = ""
                return
            if key == "RIGHT":
                self.route_index = (self.route_index + 1) % (len(PREDEFINED_ROUTES) + 1)
                self.custom_route_input = ""
                return

            from_code, to_code, _ = self._current_route_codes()
            if not from_code or not to_code:
                await asyncio.sleep(0.1)
                continue

            now = asyncio.get_event_loop().time()
            need_refresh = now >= next_refresh or not last_departures

            departures: List[Dict] = last_departures
            if need_refresh:
                fetched = await get_train_departures(from_code, to_code, num_trains=3)
                if fetched:
                    departures = fetched
                    next_refresh = now + refresh_interval
                elif not last_departures:
                    departures = []
                    next_refresh = now + refresh_interval

            if departures:
                base_calling_text = _build_calling_text_from_dep(departures[0], f"{from_code.upper()} TO {to_code.upper()}")
                scroll_len = len(base_calling_text) + scroll_window
                scroll_frames = scroll_len if scroll_len > scroll_window else 1
                current_first_time = departures[0].get("std", "")

                first_train_changed = last_first_time is not None and current_first_time and current_first_time != last_first_time

                if first_train_changed and last_departures and len(departures) >= 2:
                    font_map = load_font_map()
                    new_calling1 = _build_calling_text_from_dep(departures[0], f"{from_code.upper()} TO {to_code.upper()}")
                    new_calling2 = _build_calling_text_from_dep(departures[1], f"{from_code.upper()} TO {to_code.upper()}")
                    old_calling = last_calling_text or f"{from_code.upper()} TO {to_code.upper()}"

                    for step in range(15):
                        offset = -step
                        frame_img = _render_transition_frame(
                            last_departures,
                            departures,
                            old_calling,
                            new_calling1,
                            new_calling2,
                            offset,
                            scroll_window,
                            font_map,
                        )

                        with tempfile.NamedTemporaryFile(suffix=".bmp", delete=False) as tmp:
                            frame_img.save(tmp.name, format='BMP')
                            tmp_path = tmp.name
                        try:
                            await self.client.send_image(tmp_path)
                        finally:
                            try:
                                os.unlink(tmp_path)
                            except FileNotFoundError:
                                pass

                        key = keyboard.get_key()
                        if key == "QUIT":
                            self.in_route_selection = True
                            return
                        if key == "LEFT":
                            self.route_index = (self.route_index - 1) % (len(PREDEFINED_ROUTES) + 1)
                            self.custom_route_input = ""
                            return
                        if key == "RIGHT":
                            self.route_index = (self.route_index + 1) % (len(PREDEFINED_ROUTES) + 1)
                            self.custom_route_input = ""
                            return

                        await asyncio.sleep(0.05)

                scroll_offset = (scroll_offset + 1) % (scroll_frames if scroll_frames > 1 else 1)

                img = create_train_display_image(
                    departures,
                    from_code,
                    to_code,
                    calling_text=base_calling_text,
                    scroll_offset=scroll_offset if scroll_frames > 1 else 0,
                    scroll_window=scroll_window,
                )

                with tempfile.NamedTemporaryFile(suffix=".bmp", delete=False) as tmp:
                    img.save(tmp.name, format='BMP')
                    tmp_path = tmp.name

                try:
                    await self.client.send_image(tmp_path)
                finally:
                    try:
                        os.unlink(tmp_path)
                    except FileNotFoundError:
                        pass

                last_departures = departures
                last_first_time = departures[0].get("std", "")
                last_calling_text = base_calling_text

            else:
                await self.client.send_text(
                    "No trains",
                    animation=0,
                    speed=0,
                    font="CUSONG",
                    color="ff0000"
                )

            await asyncio.sleep(frame_sleep)

