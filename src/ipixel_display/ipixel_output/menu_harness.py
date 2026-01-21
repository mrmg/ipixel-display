"""
Menu harness that coordinates apps and WebSocket display.

Manages app lifecycle, handles input, and sends formatted text to WebSocket.
"""

import asyncio
import json
import sys
from typing import List, Optional, Sequence
from .app_interface import DisplayApp


class MenuHarness:
    """Coordinates apps and WebSocket display."""
    
    def __init__(self, apps: Sequence[DisplayApp], ws_uri: Optional[str] = None, verbose: bool = False):
        self.apps = apps
        self.ws_uri = ws_uri
        self.verbose = verbose
        self.current_app_index = 0
        self.running = True
    
    async def send_text_to_websocket(self, text: str) -> bool:
        """Send text to WebSocket as scrolling message."""
        if not self.ws_uri:
            if self.verbose:
                print(f"[HARNESS] No WebSocket URI, would display: {text}", file=sys.stderr)
            return False
        
        try:
            import websockets
            
            command = {
                "command": "send_text",
                "params": [
                    f"text={text}",
                    "animation=1",
                    "speed=100"
                ]
            }
            
            async with websockets.connect(self.ws_uri, ping_interval=None) as ws:
                await ws.send(json.dumps(command))
                if self.verbose:
                    print(f"[HARNESS] Sent to WebSocket: {text[:50]}...", file=sys.stderr)
                return True
        except Exception as e:
            print(f"[HARNESS] WebSocket error: {e}", file=sys.stderr)
            return False
    
    def get_current_app(self) -> DisplayApp:
        """Get currently active app."""
        return self.apps[self.current_app_index]
    
    async def navigate_left(self) -> None:
        """Navigate to previous app."""
        await self.get_current_app().on_exit()
        self.current_app_index = (self.current_app_index - 1) % len(self.apps)
        await self.get_current_app().on_enter()
    
    async def navigate_right(self) -> None:
        """Navigate to next app."""
        await self.get_current_app().on_exit()
        self.current_app_index = (self.current_app_index + 1) % len(self.apps)
        await self.get_current_app().on_enter()
    
    async def run_app_loop(self) -> None:
        """Main app loop - fetch data and handle input."""
        from .input_handler import AsyncKeyboardInput
        
        keyboard = AsyncKeyboardInput()
        await keyboard.start()
        
        current_app = self.get_current_app()
        await current_app.on_enter()
        
        try:
            while self.running:
                try:
                    data = await current_app.fetch_data()
                    text = "\n".join(data)
                    await self.send_text_to_websocket(text)
                    
                    key = keyboard.get_key()
                    
                    if key is not None:
                        if key == 'LEFT':
                            await self.navigate_left()
                            current_app = self.get_current_app()
                        elif key == 'RIGHT':
                            await self.navigate_right()
                            current_app = self.get_current_app()
                        elif key == 'QUIT':
                            self.running = False
                        else:
                            handled = await current_app.handle_input(key)
                            if not handled:
                                await self.navigate_left()
                                current_app = self.get_current_app()
                    
                    await asyncio.sleep(0.1)
                
                except KeyboardInterrupt:
                    self.running = False
                except Exception as e:
                    print(f"[HARNESS] Error in app loop: {e}", file=sys.stderr)
                    await asyncio.sleep(0.5)
        
        finally:
            await current_app.on_exit()
            await keyboard.stop()
    
    async def run(self) -> int:
        """Run the menu harness."""
        try:
            if self.verbose:
                print(f"[HARNESS] Starting with {len(self.apps)} apps", file=sys.stderr)
                print(f"[HARNESS] WebSocket URI: {self.ws_uri}", file=sys.stderr)
            
            await self.run_app_loop()
            return 0
        except Exception as e:
            print(f"[HARNESS] Fatal error: {e}", file=sys.stderr)
            import traceback
            traceback.print_exc(file=sys.stderr)
            return 1
