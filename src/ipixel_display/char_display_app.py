import asyncio
import random
import tempfile
import os
from pathlib import Path
from typing import List
from PIL import Image
from .websocket_client import WebSocketDisplayClient
from .display_utils import show_loading_screen

WIDTH = 64
HEIGHT = 20
CHAR_WIDTH = 3
CHAR_HEIGHT = 5
CHAR_SPACING = 1
FONT_PATH = "font_spritesheet.png"
ALT_FONT_PATH = "ipixel_output/src/ipixel_output/font_spritesheet.png"


class CharDisplayApp:
    def __init__(self, client: WebSocketDisplayClient, verbose: bool = False):
        self.client = client
        self.verbose = verbose
        self.font_map = self._load_font_map()
        self.colors = self._generate_colors()

    def _load_font_map(self):
        path = Path(__file__).parent / FONT_PATH
        if not path.exists():
            path = Path(__file__).resolve().parents[1] / ALT_FONT_PATH
        img = Image.open(path)
        pixels = img.load()
        font_map = {}
        chars_row1 = "1234567890ABCDEFGHIJK</%"
        chars_row2 = "LMNOPQRSTUVWXYZ:,.!?&>\\-"
        all_chars = [(chars_row1, 0), (chars_row2, 5)]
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
                        except Exception:
                            is_on = False
                        row.append(1 if is_on else 0)
                    bitmap.append(row)
                font_map[char] = bitmap
        font_map[' '] = [[0, 0] for _ in range(CHAR_HEIGHT)]
        return font_map

    def _generate_colors(self) -> List[tuple]:
        colors = []
        for _ in range(48):
            r = random.randint(50, 255)
            g = random.randint(50, 255)
            b = random.randint(50, 255)
            colors.append((r, g, b))
        return colors

    def _cycle_colors(self):
        first = self.colors.pop(0)
        self.colors.append(first)

    def _render_text(self, img: Image.Image, text: str, x: int, y: int, color: tuple):
        pixels = img.load()
        text_upper = text.upper()
        current_x = x
        for i, char in enumerate(text_upper):
            if char not in self.font_map:
                char = '?'
            bitmap = self.font_map[char]
            char_width = len(bitmap[0]) if bitmap else CHAR_WIDTH
            for row_idx, row in enumerate(bitmap):
                for col_idx, pixel in enumerate(row):
                    if pixel:
                        px = current_x + col_idx
                        py = y + row_idx
                        if 0 <= px < img.width and 0 <= py < img.height:
                            pixels[px, py] = color
            if i < len(text_upper) - 1:
                next_char = text_upper[i + 1]
                if char not in {':', ' ', '.'} and next_char not in {':', ' ', '.'}:
                    current_x += CHAR_SPACING
            current_x += char_width

    def _render_chars(self) -> Image.Image:
        img = Image.new('RGB', (WIDTH, HEIGHT), color=(0, 0, 0))
        
        all_chars = "1234567890ABCDEFGHIJKLMNOPQRSTUVWXYZ:,.!?&<>/%\\-"
        
        current_x = 0
        current_y = 1
        
        for i, char in enumerate(all_chars):
            if i == 16:
                current_x = 0
                current_y = 8
            elif i == 32:
                current_x = 0
                current_y = 15
            
            self._render_single_char(img, char, current_x, current_y, self.colors[i])
            
            char_width = len(self.font_map.get(char, [[0, 0, 0]])[0])
            current_x += char_width + CHAR_SPACING
        
        return img

    def _render_single_char(self, img: Image.Image, char: str, x: int, y: int, color: tuple):
        pixels = img.load()
        char_upper = char.upper()
        
        if char_upper not in self.font_map:
            char_upper = '?'
        
        bitmap = self.font_map[char_upper]
        
        for row_idx, row in enumerate(bitmap):
            for col_idx, pixel in enumerate(row):
                if pixel:
                    px = x + col_idx
                    py = y + row_idx
                    if 0 <= px < img.width and 0 <= py < img.height:
                        pixels[px, py] = color

    async def _send_image(self, img: Image.Image):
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

    async def run(self, keyboard):
        # Show loading screen
        await show_loading_screen(self.client, "Characters")
        await asyncio.sleep(0.5)
        
        while True:
            img = self._render_chars()
            await self._send_image(img)
            
            self._cycle_colors()
            
            key = keyboard.get_key()
            if key == 'QUIT':
                break
            
            await asyncio.sleep(0.1)
