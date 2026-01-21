import asyncio
import random
import tempfile
import os
from pathlib import Path
from typing import List, Tuple
from PIL import Image
from .websocket_client import WebSocketDisplayClient
from .display_utils import show_loading_screen

WIDTH = 64
HEIGHT = 20
FRAME_DELAY = 0.1
PLAYER_W = 2
PLAYER_H = 2
PLAYER_COLOR = (255, 255, 255)
OBSTACLE_COLOR = (255, 255, 0)
GROUND_COLOR = (0, 255, 0)
BG_COLOR = (0, 0, 0)
CHAR_WIDTH = 3
CHAR_HEIGHT = 5
CHAR_SPACING = 1
FONT_PATH = "font_spritesheet.png"
ALT_FONT_PATH = "ipixel_output/src/ipixel_output/font_spritesheet.png"


class RunnerGame:
    def __init__(self, client: WebSocketDisplayClient, verbose: bool = False):
        self.client = client
        self.verbose = verbose
        self.font_map = self._load_font_map()
        self.running = True
        self.high_score = 0
        self._reset()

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

    def _text_width(self, text: str) -> int:
        if not text:
            return 0
        total = 0
        text_upper = text.upper()
        for i, char in enumerate(text_upper):
            if char not in self.font_map:
                char = '?'
            bitmap = self.font_map[char]
            char_width = len(bitmap[0]) if bitmap else CHAR_WIDTH
            total += char_width
            if i < len(text_upper) - 1:
                next_char = text_upper[i + 1]
                if char not in {':', ' '} and next_char not in {':', ' '}:
                    total += CHAR_SPACING
        return total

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
                if char not in {':', ' '} and next_char not in {':', ' '}:
                    current_x += CHAR_SPACING
            current_x += char_width

    def _reset(self):
        self.player_x = 6
        self.player_y = HEIGHT - PLAYER_H - 2
        self.player_vy = 0.0
        self.obstacles: List[Tuple[float, int, int]] = []
        self.spawn_cooldown = 0
        self.speed = 2.0
        self.score = 0

    def _spawn_obstacle(self):
        height = random.choice([2, 3])
        width = random.choice([2, 3])
        self.obstacles.append((WIDTH - 1, height, width))

    def _update_player(self):
        self.player_vy += 0.7
        self.player_y += self.player_vy
        ground_y = HEIGHT - PLAYER_H - 1
        if self.player_y > ground_y:
            self.player_y = ground_y
            self.player_vy = 0.0

    def _update_obstacles(self):
        self.obstacles = [(x - self.speed, h, w) for (x, h, w) in self.obstacles if x - self.speed > -4]
        if self.spawn_cooldown <= 0:
            if random.random() < 0.24:
                self._spawn_obstacle()
                self.spawn_cooldown = random.randint(8, 14)
        else:
            self.spawn_cooldown -= 1


    def _collides(self) -> bool:
        px1 = self.player_x
        py1 = int(self.player_y)
        px2 = px1 + PLAYER_W - 1
        py2 = py1 + PLAYER_H - 1
        for ox, oh, ow in self.obstacles:
            ox1 = int(ox)
            oy1 = HEIGHT - oh - 1
            ox2 = ox1 + ow - 1
            oy2 = HEIGHT - 2
            if px2 >= ox1 and px1 <= ox2 and py2 >= oy1 and py1 <= oy2:
                return True
        return False

    def _draw_rect(self, img: Image.Image, x: int, y: int, w: int, h: int, color: tuple):
        pixels = img.load()
        for yy in range(y, y + h):
            if yy < 0 or yy >= HEIGHT:
                continue
            for xx in range(x, x + w):
                if 0 <= xx < WIDTH:
                    pixels[xx, yy] = color

    def _render(self) -> Image.Image:
        img = Image.new('RGB', (WIDTH, HEIGHT), color=BG_COLOR)
        pixels = img.load()
        for x in range(WIDTH):
            pixels[x, HEIGHT - 1] = GROUND_COLOR
        self._draw_rect(img, self.player_x, int(self.player_y), PLAYER_W, PLAYER_H, PLAYER_COLOR)
        for ox, oh, ow in self.obstacles:
            self._draw_rect(img, int(ox), HEIGHT - oh - 1, ow, oh, OBSTACLE_COLOR)
        score_text = f"S: {int(self.score):d}"
        hi_text = f"HI: {int(self.high_score):d}"
        hi_width = self._text_width(hi_text)
        self._render_text(img, score_text, 0, 0, PLAYER_COLOR)
        self._render_text(img, hi_text, WIDTH - hi_width, 0, PLAYER_COLOR)
        return img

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

    async def _death_animation(self):
        frames = []
        red = Image.new('RGB', (WIDTH, HEIGHT), color=(255, 64, 64))
        black = Image.new('RGB', (WIDTH, HEIGHT), color=BG_COLOR)
        frames.extend([red, black, red, black])
        for img in frames:
            await self._send_image(img)
            await asyncio.sleep(0.05)

    async def run(self, keyboard):
        # Show loading screen
        await show_loading_screen(self.client, "Runner")
        await asyncio.sleep(0.5)
        
        self._reset()
        while self.running:
            key = keyboard.get_key()
            if key == 'QUIT':
                self.high_score = max(self.high_score, self.score)
                break
            if key in ('UP', 'SPACE', 'ENTER') and self.player_vy == 0.0:
                self.player_vy = -3.0

            self._update_player()
            self._update_obstacles()
            self.score += 1

            if self._collides():
                self.high_score = max(self.high_score, self.score)
                await self._death_animation()
                self._reset()
                continue

            img = self._render()
            await self._send_image(img)
            await asyncio.sleep(FRAME_DELAY)

        self.high_score = max(self.high_score, self.score)
        return
