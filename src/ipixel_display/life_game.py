import asyncio
import random
import tempfile
import os
from typing import List
from PIL import Image
from .websocket_client import WebSocketDisplayClient

WIDTH = 64
HEIGHT = 20
FRAME_DELAY = 0.1
LIVE_COLOR = (255, 255, 255)
BG_COLOR = (0, 0, 0)


class LifeGame:
    def __init__(self, client: WebSocketDisplayClient, verbose: bool = False):
        self.client = client
        self.verbose = verbose
        self.grid = self._seed_cluster()
        self.running = True
        self.started = False
        self.paused = False

    def _seed_cluster(self) -> List[List[int]]:
        grid = [[0 for _ in range(WIDTH)] for _ in range(HEIGHT)]
        cx = WIDTH // 2
        cy = HEIGHT // 2
        coords = [(0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)]
        for dx, dy in coords:
            nx = (cx + dx) % WIDTH
            ny = (cy + dy) % HEIGHT
            grid[ny][nx] = 1
        for _ in range(24):
            dx = random.randint(-2, 2)
            dy = random.randint(-2, 2)
            nx = (cx + dx) % WIDTH
            ny = (cy + dy) % HEIGHT
            grid[ny][nx] = 1
        return grid

    def _step(self):
        new_grid = [[0 for _ in range(WIDTH)] for _ in range(HEIGHT)]
        for y in range(HEIGHT):
            for x in range(WIDTH):
                live_neighbors = 0
                for dy in (-1, 0, 1):
                    for dx in (-1, 0, 1):
                        if dx == 0 and dy == 0:
                            continue
                        ny = (y + dy) % HEIGHT
                        nx = (x + dx) % WIDTH
                        live_neighbors += self.grid[ny][nx]
                if self.grid[y][x]:
                    new_grid[y][x] = 1 if live_neighbors in (2, 3) else 0
                else:
                    new_grid[y][x] = 1 if live_neighbors == 3 else 0
        self.grid = new_grid

    def _render_image(self) -> Image.Image:
        img = Image.new('RGB', (WIDTH, HEIGHT), color=BG_COLOR)
        pixels = img.load()
        if pixels is None:
            return img
        for y in range(HEIGHT):
            for x in range(WIDTH):
                if self.grid[y][x]:
                    pixels[x, y] = LIVE_COLOR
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

    async def run(self, keyboard):
        await self.client.send_text("LIFE", animation=0, speed=0, font="CUSONG", color="00ffff")
        while self.running:
            key = keyboard.get_key()
            if key == 'QUIT':
                break
            if key:
                self.grid = self._seed_cluster()
                self.started = True
                self.paused = False
            if key == 'SPACE' and self.started:
                self.paused = not self.paused
            if key == 'ENTER' and self.started:
                self.grid = self._seed_cluster()
                self.paused = False

            if self.started and not self.paused:
                self._step()
                img = self._render_image()
                await self._send_image(img)
            await asyncio.sleep(FRAME_DELAY)

        return
