import asyncio
import sys
from typing import Optional


class AsyncKeyboardInput:
    def __init__(self):
        self._queue = asyncio.Queue()
        self._running = False
        self._task = None
        
    async def start(self):
        self._running = True
        self._task = asyncio.create_task(self._read_input_loop())
    
    async def stop(self):
        self._running = False
        if self._task:
            try:
                await asyncio.wait_for(self._task, timeout=1.0)
            except asyncio.TimeoutError:
                self._task.cancel()
    
    async def _read_input_loop(self):
        try:
            if sys.platform != 'win32':
                import tty
                import termios
                
                fd = sys.stdin.fileno()
                old_settings = termios.tcgetattr(fd)
                
                try:
                    tty.setraw(fd)
                    
                    while self._running:
                        import select
                        ready, _, _ = select.select([sys.stdin], [], [], 0.05)
                        
                        if ready:
                            ch = sys.stdin.read(1)
                            key = None
                            if ch == '\x1b':
                                next_ch = sys.stdin.read(1)
                                if next_ch == '[':
                                    arrow_ch = sys.stdin.read(1)
                                    if arrow_ch == 'A':
                                        key = 'UP'
                                    elif arrow_ch == 'B':
                                        key = 'DOWN'
                                    elif arrow_ch == 'C':
                                        key = 'RIGHT'
                                    elif arrow_ch == 'D':
                                        key = 'LEFT'
                            elif ch == 'q':
                                key = 'QUIT'
                            elif ch == '\r' or ch == '\n':
                                key = 'ENTER'
                            elif ch == '\x7f':  # Backspace
                                key = 'BACKSPACE'
                            elif ch.isprintable():
                                key = ch.upper()
                            
                            if key:
                                self._queue.put_nowait(key)
                        else:
                            await asyncio.sleep(0.01)
                            
                finally:
                    termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)
            else:
                import msvcrt
                while self._running:
                    if msvcrt.kbhit():
                        ch = msvcrt.getch()
                        key = None
                        if ch == b'\xe0':
                            arrow_ch = msvcrt.getch()
                            if arrow_ch == b'H':
                                key = 'UP'
                            elif arrow_ch == b'P':
                                key = 'DOWN'
                            elif arrow_ch == b'M':
                                key = 'RIGHT'
                            elif arrow_ch == b'K':
                                key = 'LEFT'
                        elif ch == b'q':
                            key = 'QUIT'
                        elif ch == b'\r' or ch == b'\n':
                            key = 'ENTER'
                        elif ch.isprintable():
                            try:
                                key = ch.decode().upper()
                            except Exception:
                                pass
                        
                        if key:
                            self._queue.put_nowait(key)
                    else:
                        await asyncio.sleep(0.01)
                        
        except Exception as e:
            print(f"Input handler error: {e}", file=sys.stderr)
    
    def get_key(self) -> Optional[str]:
        """Get the next key from the queue (non-blocking)."""
        try:
            return self._queue.get_nowait()
        except asyncio.QueueEmpty:
            return None
