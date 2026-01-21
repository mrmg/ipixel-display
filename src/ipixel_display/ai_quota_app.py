"""AI Quota app for iPIXEL display - visualizes AI service usage limits."""

import asyncio
import tempfile
import os
from pathlib import Path
from typing import Optional, List, Dict, Tuple
from PIL import Image

from .websocket_client import WebSocketDisplayClient
from .input_handler import AsyncKeyboardInput
from .display_utils import show_loading_screen
from .ai_quota.calculator import calculate_quota


WIDTH = 64
HEIGHT = 20

CHAR_WIDTH = 3
CHAR_HEIGHT = 5
CHAR_SPACING = 1

PROVIDERS = [
    {"id": "anthropic-via-copilot", "name": "CoPilot", "color": (0, 255, 0)},
    {"id": "anthropic", "name": "Claude", "color": (255, 140, 0)},
    {"id": "openai", "name": "Codex", "color": (0, 100, 255)},
    {"id": "gemini", "name": "Gemini", "color": (255, 255, 0)},
]

# Visual configuration
BAR_HEIGHT = 12
LABEL_Y_POS = 1
BAR_Y_POS = LABEL_Y_POS + CHAR_HEIGHT + 2
BG_COLOR = (0, 0, 0)

PROVIDER_DISPLAY_DURATION = 5
ROTATION_INTERVAL = 10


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


class AIQuotaApp:
    
    def __init__(self, client: WebSocketDisplayClient, verbose: bool = False):
        self.client = client
        self.verbose = verbose
        self.running = False
        self.current_provider_index = 0
        self.font_map = load_font_map()
    
    async def get_quota_data(self, provider_id: str) -> Dict:
        try:
            return calculate_quota(provider_id, "today")
        except Exception as e:
            return {"error": str(e), "percentage": 0.0, "cost": 0.0}
    

    def create_quota_bar_image(
        self,
        provider_name: str,
        usage: float,
        provider_color: Tuple[int, int, int]
    ) -> Image.Image:
        img = Image.new('RGB', (WIDTH, HEIGHT), color=BG_COLOR)
        pixels = img.load()
        
        # Left-align percentage in top-left
        percentage_text = f"{int(usage * 100)}%"
        render_text(img, percentage_text, 0, LABEL_Y_POS, (255, 255, 255), self.font_map)
        
        # Right-align provider name
        name_width = get_text_width(provider_name, self.font_map)
        text_x = WIDTH - name_width
        render_text(img, provider_name, text_x, LABEL_Y_POS, provider_color, self.font_map)
        
        # Fill bar pixel-by-pixel: top-left, working DOWN each column, then right
        total_pixels = WIDTH * BAR_HEIGHT
        filled_pixels = int(total_pixels * min(1.0, max(0.0, usage)))
        danger_columns = 10  # Last 10 columns are the danger zone
        danger_bg_color = (40, 0, 0)  # Dark red background for danger zone

        pixel_count = 0
        for x in range(WIDTH):
            for y in range(BAR_Y_POS, BAR_Y_POS + BAR_HEIGHT):
                if 0 <= x < WIDTH and 0 <= y < HEIGHT:
                    if pixel_count < filled_pixels:
                        pixels[x, y] = provider_color
                    else:
                        # Dark red background for unfilled danger zone (last 10 columns)
                        if x >= WIDTH - danger_columns:
                            pixels[x, y] = danger_bg_color
                        else:
                            pixels[x, y] = (40, 40, 40)
                    pixel_count += 1
        
        return img
    
    async def display_provider(
        self,
        provider: Dict,
        duration: int = PROVIDER_DISPLAY_DURATION,
        keyboard: Optional[AsyncKeyboardInput] = None,
        interrupt_check = None
    ) -> int:
        provider_id = provider["id"]
        provider_name = provider["name"]
        provider_color = provider["color"]
        
        quota_data = await self.get_quota_data(provider_id)
        
        if "error" in quota_data:
            usage = 0.0
            if self.verbose:
                print(f"[AIQuota] {provider_name}: {quota_data['error']}")
        else:
            usage = quota_data.get("percentage", 0.0) / 100.0
            if self.verbose:
                cost = quota_data.get("cost", 0.0)
                print(f"[AIQuota] {provider_name}: {usage * 100:.1f}% used (${cost:.2f})")
        
        img = self.create_quota_bar_image(provider_name, usage, provider_color)
        
        with tempfile.NamedTemporaryFile(suffix=".bmp", delete=False) as tmp:
            img.save(tmp.name, format="BMP")
            tmp_path = tmp.name
        
        try:
            await self.client.send_image(tmp_path)
        finally:
            os.unlink(tmp_path)
        
        for _ in range(duration * 10):
            if keyboard and keyboard.get_key() == 'QUIT':
                self.running = False
                return duration

            if interrupt_check and interrupt_check():
                return duration
            
            await asyncio.sleep(0.1)
        
        return duration
    
    async def display_once(
        self,
        keyboard: Optional[AsyncKeyboardInput] = None,
        interrupt_check = None
    ) -> int:
        """
        Display quota for one provider (rotates through providers).
        
        Args:
            keyboard: Optional keyboard input handler
            interrupt_check: Optional callable that returns True if should interrupt
        
        Returns:
            Duration displayed in seconds
        """
        provider = PROVIDERS[self.current_provider_index]
        duration = await self.display_provider(provider, keyboard=keyboard, interrupt_check=interrupt_check)
        
        # Rotate to next provider
        self.current_provider_index = (self.current_provider_index + 1) % len(PROVIDERS)
        
        return duration
    
    async def run(self, keyboard: AsyncKeyboardInput):
        self.running = True

        try:
            # Show loading screen IMMEDIATELY before fetching quota data
            await show_loading_screen(self.client, "AI Quota")

            while self.running:
                await self.display_once(keyboard=keyboard)
                
                if keyboard.get_key() == 'QUIT':
                    self.running = False
                    return
                
                await asyncio.sleep(1)
        
        except KeyboardInterrupt:
            pass
        finally:
            self.running = False
