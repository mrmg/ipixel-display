import asyncio
import sys
from typing import Optional


class AsyncKeyboardInput:
    def __init__(self):
        self.last_key = None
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
                            if ch == '\x1b':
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
                            elif ch == 'q':
                                self.last_key = 'QUIT'
                            elif ch == '\r' or ch == '\n':
                                self.last_key = 'ENTER'
                            elif ch.isalnum():
                                self.last_key = ch.upper()
                        else:
                            await asyncio.sleep(0.01)
                            
                finally:
                    termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)
            else:
                import msvcrt
                while self._running:
                    if msvcrt.kbhit():
                        ch = msvcrt.getch()
                        if ch == b'\xe0':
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
                        elif ch == b'\r' or ch == b'\n':
                            self.last_key = 'ENTER'
                        elif ch.isalnum():
                            try:
                                self.last_key = ch.decode().upper()
                            except Exception:
                                self.last_key = None
                    else:
                        await asyncio.sleep(0.01)
                        
        except Exception as e:
            print(f"Input handler error: {e}", file=sys.stderr)
    
    def get_key(self) -> Optional[str]:
        key = self.last_key
        self.last_key = None
        return key
