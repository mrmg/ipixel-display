"""
Non-blocking async keyboard input handler for terminal games.
Handles arrow keys and other input without blocking the game loop.
"""

import asyncio
import sys
import os
from typing import Optional, Callable


class AsyncKeyboardInput:
    """Async keyboard input handler for terminal."""
    
    def __init__(self):
        self.last_key = None
        self._running = False
        self._task = None
        
    async def start(self):
        """Start listening for keyboard input."""
        self._running = True
        self._task = asyncio.create_task(self._read_input_loop())
    
    async def stop(self):
        """Stop listening for keyboard input."""
        self._running = False
        if self._task:
            try:
                await asyncio.wait_for(self._task, timeout=1.0)
            except asyncio.TimeoutError:
                self._task.cancel()
    
    async def _read_input_loop(self):
        """Read input in background without blocking."""
        try:
            # Configure terminal for non-blocking input
            if sys.platform != 'win32':
                import tty
                import termios
                
                fd = sys.stdin.fileno()
                old_settings = termios.tcgetattr(fd)
                
                try:
                    tty.setraw(fd)
                    
                    while self._running:
                        # Use select for non-blocking read on Unix
                        import select
                        ready, _, _ = select.select([sys.stdin], [], [], 0.05)
                        
                        if ready:
                            ch = sys.stdin.read(1)
                            if ch == '\x1b':  # Escape sequence
                                next_ch = sys.stdin.read(1)
                                if next_ch == '[':
                                    arrow_ch = sys.stdin.read(1)
                                    if arrow_ch == 'A':
                                        self.last_key = 'UP'
                                    elif arrow_ch == 'B':
                                        self.last_key = 'DOWN'
                                    elif arrow_ch == 'C':
                                        self.last_key = 'RIGHT'
                                    elif arrow_ch == 'D':
                                        self.last_key = 'LEFT'
                            elif ch == '\r' or ch == '\n':
                                self.last_key = 'ENTER'
                            elif ch == '\x7f':  # Backspace
                                self.last_key = 'BACKSPACE'
                            elif ch == 'q':
                                self.last_key = 'QUIT'
                            else:
                                self.last_key = ch
                        else:
                            await asyncio.sleep(0.01)
                            
                finally:
                    termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)
            else:
                # Windows implementation
                import msvcrt
                while self._running:
                    if msvcrt.kbhit():
                        ch = msvcrt.getch()
                        if ch == b'\xe0':  # Arrow key prefix on Windows
                            arrow_ch = msvcrt.getch()
                            if arrow_ch == b'H':
                                self.last_key = 'UP'
                            elif arrow_ch == b'P':
                                self.last_key = 'DOWN'
                            elif arrow_ch == b'M':
                                self.last_key = 'RIGHT'
                            elif arrow_ch == b'K':
                                self.last_key = 'LEFT'
                        elif ch == b'q':
                            self.last_key = 'QUIT'
                    else:
                        await asyncio.sleep(0.01)
                        
        except Exception as e:
            print(f"Input handler error: {e}", file=sys.stderr)
    
    def get_key(self) -> Optional[str]:
        """Get the last key pressed (non-blocking)."""
        key = self.last_key
        self.last_key = None
        return key
