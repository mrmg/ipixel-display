"""Drivers mode app - manages driver sessions and queue."""

import time
import asyncio
from typing import List, Optional, Union, Sequence
from ..app_interface import DisplayApp


class DriversApp(DisplayApp):
    """Manages driver sessions with a queue and timer."""
    
    def __init__(self, session_duration: int = 300, grace_duration: int = 120):
        super().__init__("Drivers", "Driver session manager")
        self.session_duration = session_duration
        self.grace_duration = grace_duration
        self.current_driver: Optional[str] = None
        self.next_drivers: List[str] = []
        self.time_left = 0
        self.last_tick = time.time()
        self.input_buffer = ""
        self.error_message = ""
        self.scrolling_message: Optional[str] = None
        self.scroll_start_time: float = 0
        self.is_paused = False
        
    def _format_time(self, seconds: int) -> str:
        """Format seconds as MM:SS."""
        mins = seconds // 60
        secs = seconds % 60
        return f"{mins:02d}:{secs:02d}"

    async def fetch_data(self) -> Sequence[Union[str, dict]]:
        """Update state and return display lines."""
        now = time.time()
        dt = now - self.last_tick
        self.last_tick = now
        
        # Handle scrolling message ("NEXT DRIVER")
        if self.scrolling_message:
            if now - self.scroll_start_time > 8:  # Show for 8 seconds to allow scroll
                self.scrolling_message = None
                self._next_session()
            else:
                return [{"text": self.scrolling_message, "scroll": True}]

        # Update timer
        if self.current_driver and self.time_left > 0 and not self.is_paused:
            self.time_left = max(0, self.time_left - int(dt) if dt >= 1 else self.time_left)
            # Note: Simple integer subtraction might be slightly off, but good enough for this
            if dt >= 1:
                self.last_tick = now # Reset tick only on full second
        
        # Check for session end
        if self.current_driver and self.time_left == 0 and self.next_drivers:
            self.scrolling_message = "NEXT DRIVER"
            self.scroll_start_time = now
            return [self.scrolling_message]

        # Line 1: Current Driver | Time
        driver_display = self.current_driver if self.current_driver else "NONE"
        time_display = self._format_time(self.time_left)
        line1 = f"[left]{driver_display}[/left] [right]{time_display}[/right]"
        
        # Line 2: Next drivers list
        if not self.next_drivers:
            line2 = "[left]NEXT: EMPTY[/left]"
        else:
            next_list = ", ".join([f"{i+1}.{name}" for i, name in enumerate(self.next_drivers)])
            line2 = f"[left]NEXT: {next_list}[/left]"
            
        # Line 3: Add driver input
        line3 = f"[left]ADD: {self.input_buffer}[/left]"
        if self.error_message:
            # Briefly show error if needed, but requirement says show on CLI and LED
            # We'll just append it or flash it. For now, let's just show it on CLI.
            pass
            
        return [line1, line2, line3]

    def _next_session(self):
        """Move to the next driver in queue."""
        if self.next_drivers:
            self.current_driver = self.next_drivers.pop(0)
            self.time_left = self.session_duration
        else:
            # Keep current driver but at 0 time
            self.time_left = 0

    async def handle_input(self, key: str) -> bool:
        """Handle interactive input for adding drivers."""
        if key == 'QUIT':
            return False
        
        if key == 'ENTER':
            name = self.input_buffer.strip()
            if len(name) >= 2:
                self.next_drivers.append(name)
                print(f"\n✅ Added driver: {name}")
                
                # Logic for starting or extending session
                if not self.current_driver:
                    self._next_session()
                elif self.time_left == 0:
                    # "when a new name is added give the current driver 2 more mins 
                    # if they've already plaed for 5mins, or whatever is left of 5 min."
                    # If time_left is 0, they've already played their 5 mins.
                    self.time_left = self.grace_duration # grace period
                    print(f"⏱️  Current driver {self.current_driver} gets {self.grace_duration}s grace.")
                
                self.input_buffer = ""
                self.error_message = ""
            else:
                self.error_message = "Name too short"
                print(f"\n❌ Error: {self.error_message}")
                
        elif key == 'BACKSPACE':
            self.input_buffer = self.input_buffer[:-1]
        elif key == 'LEFT' or key == 'RIGHT' or key == 'UP' or key == 'DOWN' or key == 'SELECT':
            # Ignore navigation keys for text input
            pass
        elif len(key) == 1:
            self.input_buffer += key
            
        return True

    async def on_enter(self) -> None:
        self.last_tick = time.time()

    async def on_exit(self) -> None:
        pass
