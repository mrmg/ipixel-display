import asyncio
import tempfile
import os
import time
import json
from pathlib import Path
from typing import Optional
from datetime import datetime, timedelta
from PIL import Image

from .websocket_client import WebSocketDisplayClient
from .input_handler import AsyncKeyboardInput


# Display dimensions
WIDTH = 64
HEIGHT = 20

# Bitmap font constants (from trains_app.py)
CHAR_WIDTH = 3
CHAR_HEIGHT = 5
CHAR_SPACING = 1

# Timer configuration
WORK_DURATION_MINUTES = 25
BREAK_DURATION_MINUTES = 5
WORK_START_HOUR = 9
WORK_START_MINUTE = 0
WORK_END_HOUR = 17
WORK_END_MINUTE = 30

# Visual configuration
BAR_HEIGHT = 12
LABEL_Y_POS = 1
BAR_Y_POS = LABEL_Y_POS + CHAR_HEIGHT + 2
BAR_COLOR_WORK = (0, 200, 255)
BAR_COLOR_BREAK = (0, 255, 0)
LABEL_COLOR = (255, 255, 255)
BG_COLOR = (0, 0, 0)


def get_session_file_path() -> Path:
    return Path(__file__).parent / "data" / "focus_session.json"


def load_session_data() -> dict:
    session_file = get_session_file_path()
    if session_file.exists():
        try:
            with open(session_file, 'r') as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            return {}
    return {}


def save_session_data(data: dict):
    session_file = get_session_file_path()
    session_file.parent.mkdir(parents=True, exist_ok=True)
    with open(session_file, 'w') as f:
        json.dump(data, f, indent=2)


def get_current_period_start() -> datetime:
    now = datetime.now()
    today_start = now.replace(hour=WORK_START_HOUR, minute=WORK_START_MINUTE, second=0, microsecond=0)
    
    minutes_since_start = int((now - today_start).total_seconds() / 60)
    period_index = minutes_since_start // 30
    period_start_minutes = period_index * 30
    
    return today_start + timedelta(minutes=period_start_minutes)


def is_work_hours() -> bool:
    now = datetime.now()
    work_start = now.replace(hour=WORK_START_HOUR, minute=WORK_START_MINUTE, second=0, microsecond=0)
    work_end = now.replace(hour=WORK_END_HOUR, minute=WORK_END_MINUTE, second=0, microsecond=0)
    return work_start <= now < work_end


def is_work_period() -> bool:
    if not is_work_hours():
        return False
    
    now = datetime.now()
    today_start = now.replace(hour=WORK_START_HOUR, minute=WORK_START_MINUTE, second=0, microsecond=0)
    minutes_since_start = int((now - today_start).total_seconds() / 60)
    period_index = minutes_since_start // 30
    
    # Even periods (0, 2, 4...) are work, odd (1, 3, 5...) are break
    return period_index % 2 == 0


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


def get_text_width(text: str, font_map: dict) -> int:
    """Calculate pixel width of text."""
    if not text:
        return 0
    
    width = 0
    text_upper = text.upper()
    for i, char in enumerate(text_upper):
        if char not in font_map:
            char = '?'
        bitmap = font_map[char]
        char_width = len(bitmap[0]) if bitmap else CHAR_WIDTH
        width += char_width
        if i < len(text_upper) - 1:
            next_char = text_upper[i + 1]
            if char not in {':', ' '} and next_char not in {':', ' '}:
                width += CHAR_SPACING
    return width


class FocusTimeApp:
    
    def __init__(self, client: WebSocketDisplayClient, verbose: bool = False):
        self.client = client
        self.verbose = verbose
        self.running = False
        self.font_map = load_font_map()
    
    def get_current_state(self) -> tuple[str, int, float, int]:
        """Returns (label, duration_seconds, progress, remaining_seconds)"""
        now = datetime.now()
        midnight = now.replace(hour=0, minute=0, second=0, microsecond=0)

        # Calculate elapsed seconds within current 30-min period
        seconds_since_midnight = int((now - midnight).total_seconds())
        period_seconds = 30 * 60  # 30 minutes
        elapsed_in_period = seconds_since_midnight % period_seconds

        work_duration = WORK_DURATION_MINUTES * 60  # 25 minutes
        break_duration = BREAK_DURATION_MINUTES * 60  # 5 minutes

        # First 25 minutes of each 30-minute period is FOCUS, last 5 is BREAK
        if elapsed_in_period < work_duration:
            progress = elapsed_in_period / work_duration
            remaining = work_duration - elapsed_in_period
            return ("FOCUS", work_duration, progress, remaining)
        else:
            elapsed_in_break = elapsed_in_period - work_duration
            progress = elapsed_in_break / break_duration
            remaining = break_duration - elapsed_in_break
            return ("BREAK", break_duration, progress, remaining)
    
    def create_progress_bar_image(self, label: str, progress: float, is_work: bool, remaining_seconds: int) -> Image.Image:
        img = Image.new('RGB', (WIDTH, HEIGHT), color=BG_COLOR)
        
        # Render label on left
        render_text(img, label, 0, LABEL_Y_POS, LABEL_COLOR, self.font_map)
        
        # Render countdown timer on right (MM:SS format)
        minutes = remaining_seconds // 60
        seconds = remaining_seconds % 60
        timer_text = f"{minutes:02d}:{seconds:02d}"
        timer_width = get_text_width(timer_text, self.font_map)
        timer_x = WIDTH - timer_width
        render_text(img, timer_text, timer_x, LABEL_Y_POS, LABEL_COLOR, self.font_map)
        
        # Render progress bar pixel-by-pixel: top-left, working DOWN each column, then right
        bar_color = BAR_COLOR_WORK if is_work else BAR_COLOR_BREAK
        total_pixels = WIDTH * BAR_HEIGHT
        filled_pixels = int(total_pixels * min(1.0, max(0.0, progress)))

        pixels = img.load()
        pixel_count = 0
        for x in range(WIDTH):
            for y in range(BAR_Y_POS, BAR_Y_POS + BAR_HEIGHT):
                if 0 <= x < WIDTH and 0 <= y < HEIGHT:
                    if pixel_count < filled_pixels:
                        pixels[x, y] = bar_color
                    else:
                        pixels[x, y] = (40, 40, 40)
                    pixel_count += 1

        return img
    
    async def display_once(
        self,
        duration: Optional[int] = None,
        keyboard: Optional[AsyncKeyboardInput] = None,
        interrupt_check = None
    ) -> int:
        state_label, state_duration, initial_progress, initial_remaining = self.get_current_state()
        
        if self.verbose:
            print(f"[FocusTime] Current state: {state_label}, Progress: {initial_progress * 100:.1f}%")
        
        display_start = time.time()
        max_display_time = duration if duration else 30
        
        while (time.time() - display_start) < max_display_time:
            if keyboard and keyboard.get_key() == 'QUIT':
                if self.verbose:
                    print("[FocusTime] Quit requested")
                self.running = False
                return int(time.time() - display_start)
            
            if interrupt_check and interrupt_check():
                if self.verbose:
                    print("[FocusTime] Interrupted by priority event")
                return int(time.time() - display_start)
            
            state_label, _, progress, remaining = self.get_current_state()
            is_work = state_label == "FOCUS"
            
            img = self.create_progress_bar_image(state_label, progress, is_work, remaining)
            
            with tempfile.NamedTemporaryFile(suffix=".bmp", delete=False) as tmp:
                img.save(tmp.name, format="BMP")
                tmp_path = tmp.name
            
            try:
                await self.client.send_image(tmp_path)
            finally:
                os.unlink(tmp_path)
            
            await asyncio.sleep(1.0)  # Update every second for countdown
        
        return int(time.time() - display_start)
    
    async def run(self, keyboard: AsyncKeyboardInput):
        self.running = True
        
        try:
            while self.running:
                await self.display_once(duration=30, keyboard=keyboard)
                
                if keyboard.get_key() == 'QUIT':
                    self.running = False
                    return
        
        except KeyboardInterrupt:
            pass
        finally:
            self.running = False
