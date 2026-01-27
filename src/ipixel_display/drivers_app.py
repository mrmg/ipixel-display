import asyncio
import time
import io
import os
import sys
import json
import random
from pathlib import Path
from typing import List, Optional
from PIL import Image, ImageDraw

from .websocket_client import WebSocketDisplayClient
from .input_handler import AsyncKeyboardInput
from .display_utils import (
    WIDTH, HEIGHT, CHAR_HEIGHT, 
    load_font_map, render_text, get_text_width,
    responsive_wait, show_loading_screen
)
from .car_sprites import CAR_SPRITES


class DriversApp:
    STATE_FILE = Path(__file__).parent / "data" / "drivers_state.json"

    def __init__(self, client: WebSocketDisplayClient, verbose: bool = False, session_duration: int = 300, grace_duration: int = 120):
        self.client = client
        self.verbose = verbose
        self.session_duration = session_duration
        self.grace_duration = grace_duration
        self.running = False
        
        self.current_driver: Optional[str] = None
        self.next_drivers: List[str] = []
        self.time_left = 0
        self.total_time_played = 0
        self.last_tick = time.time()
        
        self.input_buffer = ""
        self.error_message = ""
        self.scrolling_message: Optional[str] = None
        self.scroll_start_time: float = 0
        self.current_car_sprite = None
        
        self.font_map = load_font_map()
        self._load_state()

    def _format_time(self, seconds: int) -> str:
        mins = seconds // 60
        secs = seconds % 60
        return f"{mins:02d}:{secs:02d}"

    def _next_session(self):
        if self.next_drivers:
            self.current_driver = self.next_drivers.pop(0)
            self.time_left = self.session_duration
            self.total_time_played = 0
        else:
            self.time_left = 0
        self._save_state()

    def _save_state(self):
        """Save current state to JSON file."""
        try:
            state = {
                "current_driver": self.current_driver,
                "next_drivers": self.next_drivers,
                "time_left": self.time_left,
                "total_time_played": self.total_time_played
            }
            self.STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
            with open(self.STATE_FILE, "w") as f:
                json.dump(state, f)
        except Exception as e:
            if self.verbose:
                print(f"Error saving state: {e}")

    def _load_state(self):
        """Load state from JSON file."""
        try:
            if self.STATE_FILE.exists():
                if self.STATE_FILE.stat().st_size == 0:
                    return
                with open(self.STATE_FILE, "r") as f:
                    state = json.load(f)
                    self.current_driver = state.get("current_driver")
                    self.next_drivers = state.get("next_drivers", [])
                    self.time_left = state.get("time_left", 0)
                    self.total_time_played = state.get("total_time_played", 0)
                    if self.verbose:
                        print(f"Loaded state: {len(self.next_drivers)} drivers waiting")
        except (json.JSONDecodeError, Exception) as e:
            print(f"Error loading state (resetting): {e}", file=sys.stderr)
            # If corrupted, we just start fresh
            self.current_driver = None
            self.next_drivers = []
            self.time_left = 0
            self.total_time_played = 0

    def _draw_sprite(self, img, sprite, x, y):
        """Draw a pixel sprite onto the image."""
        if not sprite:
            return
        pixels = img.load()
        for row_idx, row in enumerate(sprite):
            for col_idx, color in enumerate(row):
                if color:
                    px = x + col_idx
                    py = y + row_idx
                    if 0 <= px < WIDTH and 0 <= py < HEIGHT:
                        pixels[px, py] = color

    async def render_and_send(self):
        # Create background: white when scrolling_message is active so the
        # whole canvas is white; otherwise keep the normal black background.
        if self.scrolling_message:
            img = Image.new('RGB', (WIDTH, HEIGHT), color=(255, 255, 255))
        else:
            img = Image.new('RGB', (WIDTH, HEIGHT), color=(0, 0, 0))

        now = time.time()
        
        # Handle scrolling message (eg. "NEXT DRIVER: Name")
        if self.scrolling_message:
            text_width = get_text_width(self.scrolling_message, self.font_map)
            car_width = len(self.current_car_sprite[0]) if self.current_car_sprite else 0
            total_width = text_width + car_width + 5 # 5px gap
            
            # Simple horizontal scroll
            elapsed = now - self.scroll_start_time
            x = WIDTH - int(elapsed * 20) # 20 pixels per second
            
            if x < -total_width:
                # once scrolled fully off, clear message and move to next session
                self.scrolling_message = None
                self.current_car_sprite = None
                self._next_session()
                return await self.render_and_send()

            # compute vertical positions
            text_y = (HEIGHT - CHAR_HEIGHT) // 2
            sprite_h = len(self.current_car_sprite) if self.current_car_sprite else 0
            sprite_y = (HEIGHT - sprite_h) // 2 if self.current_car_sprite else text_y

            # compute where text will be
            if self.current_car_sprite:
                text_x = x + car_width + 5
            else:
                text_x = x

            # background rectangle bounds (cover only area needed)
            # Use white background with dark blue text
            WHITE_BG = (255, 255, 255)
            DARK_BLUE = (0, 51, 102)
            BG_PADDING = 1

            left = max(0, min(x, text_x))
            right = min(WIDTH, max(text_x + text_width, x + car_width))
            top = max(0, min(sprite_y, text_y) - BG_PADDING)
            bottom = min(HEIGHT, max(sprite_y + sprite_h, text_y + CHAR_HEIGHT) + BG_PADDING)

            # Background is already white for the scrolling message, so no
            # need to draw a specific rectangle. Keep DARK_BLUE text and an
            # adjusted car sprite (map pure-white highlights to light gray)
            # so they remain visible on the white background.
            draw = ImageDraw.Draw(img)

            # Render text in dark blue
            render_text(img, self.scrolling_message, text_x, text_y, DARK_BLUE, self.font_map)

            # Draw car leading the text
            if self.current_car_sprite:
                # Map any pure-white sprite pixels to light gray so highlights remain visible on white
                adjusted_sprite = []
                for row in self.current_car_sprite:
                    new_row = []
                    for c in row:
                        if not c:
                            new_row.append(None)
                        elif c == (255, 255, 255):
                            new_row.append((220, 220, 220))
                        else:
                            new_row.append(c)
                    adjusted_sprite.append(new_row)
                self._draw_sprite(img, adjusted_sprite, x, sprite_y)
        else:
            # Line 1: Current Driver | Time
            driver_display = self.current_driver if self.current_driver else "NONE"
            time_display = self._format_time(self.time_left)
            
            # Left: Driver
            render_text(img, driver_display, 0, 0, (255, 255, 255), self.font_map)
            
            # Right: Time
            time_width = get_text_width(time_display, self.font_map)
            render_text(img, time_display, WIDTH - time_width, 0, (255, 255, 0), self.font_map)
            
            # Line 2: Next drivers list (render without numbers, alternating colors)
            if not self.next_drivers:
                render_text(img, "NEXT: EMPTY", 0, 7, (0, 255, 255), self.font_map)
            else:
                prefix = "NEXT: "
                separator = "  "  # Two spaces for separation instead of commas

                # Calculate total width of the combined line for scrolling
                total_width = get_text_width(prefix, self.font_map)
                for i, name in enumerate(self.next_drivers):
                    total_width += get_text_width(name, self.font_map)
                    if i < len(self.next_drivers) - 1:
                        total_width += get_text_width(separator, self.font_map)

                # Scroll if necessary
                if total_width > WIDTH:
                    x2 = WIDTH - int(now * 15) % (total_width + WIDTH)
                else:
                    x2 = 0

                # Chain rendering: prefix, names (alternating colors), separators
                cur_x = render_text(img, prefix, x2, 7, (255, 191, 0), self.font_map)
                for i, name in enumerate(self.next_drivers):
                    # Keep the NEXT: prefix as Light Blue (0,255,255).
                    # Alternate driver names between Light Blue and Amber (255,191,0)
                    color = (0, 255, 255) if (i % 2 == 0) else (255, 191, 0)
                    cur_x = render_text(img, name, cur_x, 7, color, self.font_map)
                    if i < len(self.next_drivers) - 1:
                        cur_x = render_text(img, separator, cur_x, 7, (255, 255, 255), self.font_map)
            
            # Line 3: Add driver input
            line3 = f"ADD: {self.input_buffer}"
            render_text(img, line3, 0, 14, (255, 0, 255), self.font_map)

        # Send to display using BytesIO
        buffer = io.BytesIO()
        img.save(buffer, format='BMP')
        await self.client.send_image(buffer.getvalue())

    async def run(self, keyboard: AsyncKeyboardInput):
        self.running = True
        self.last_tick = time.time()
        
        # Start session if drivers are waiting but none is active
        if not self.current_driver and self.next_drivers:
            self._next_session()
            
        await show_loading_screen(self.client, "Drivers")
        await asyncio.sleep(0.5)
        
        try:
            while self.running:
                now = time.time()
                dt = now - self.last_tick
                
                # Update timer
                if self.current_driver and self.time_left > 0 and not self.scrolling_message:
                    if dt >= 1.0:
                        self.time_left = max(0, self.time_left - 1)
                        self.total_time_played += 1
                        self.last_tick = now
                else:
                    self.last_tick = now

                # Check for session end
                if self.current_driver and self.time_left == 0 and self.next_drivers and not self.scrolling_message:
                    # Show which driver is next in the scrolling message
                    self.scrolling_message = f"NEXT DRIVER: {self.next_drivers[0]}"
                    self.scroll_start_time = now
                    self.current_car_sprite = random.choice(CAR_SPRITES)
                    # Persist that we have queued a scrolling message
                    self._save_state()

                # Handle all pending input
                while True:
                    key = keyboard.get_key()
                    if not key:
                        break
                        
                    if key == 'QUIT':
                        self.running = False
                        break
                    elif key == 'ENTER':
                        name = self.input_buffer.strip()
                        if len(name) >= 2:
                            if name in self.next_drivers or name == self.current_driver:
                                self.error_message = "Already in list"
                                if self.verbose:
                                    print(f"\n⚠️  {name} is already in the list")
                            else:
                                self.next_drivers.append(name)
                                if self.verbose:
                                    print(f"\n✅ Added driver: {name}")
                                self._save_state()
                                
                            if not self.current_driver:
                                self._next_session()
                            elif self.time_left == 0:
                                # Logic: 2 mins grace if played full session, else remainder of session
                                if self.total_time_played >= self.session_duration:
                                    self.time_left = self.grace_duration # grace period
                                    if self.verbose:
                                        print(f"⏱️  Current driver {self.current_driver} gets {self.grace_duration}s grace.")
                                else:
                                    self.time_left = self.session_duration - self.total_time_played
                                    if self.verbose:
                                        print(f"⏱️  Current driver {self.current_driver} gets {self.time_left}s remaining.")
                                self._save_state()

                            self.input_buffer = ""
                            self.error_message = ""

                        else:
                            self.error_message = "Name too short"
                            if self.verbose:
                                print(f"\n❌ Error: {self.error_message}")
                    elif key == 'BACKSPACE':
                        self.input_buffer = self.input_buffer[:-1]
                    elif len(key) == 1:
                        self.input_buffer += key
                
                if not self.running:
                    break

                await self.render_and_send()
                await asyncio.sleep(0.05) # Faster loop for better responsiveness

        except Exception as e:
            print(f"DriversApp crash: {e}", file=sys.stderr)
            import traceback
            traceback.print_exc(file=sys.stderr)
        finally:
            self.running = False
