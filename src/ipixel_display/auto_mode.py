"""Auto Mode Orchestrator for iPIXEL Display.

This module manages automatic cycling through different display modes with
intelligent priority-based interrupts. It coordinates:
- Normal mode cycling (Envoyer → Football → Trains → Quote → repeat)
- Logo transitions between modes
- Priority interrupts for deployment status and train delays
- Background polling of all data sources
"""

import asyncio
import tempfile
import os
from pathlib import Path
from typing import Optional, List, Dict
from PIL import Image

from .websocket_client import WebSocketDisplayClient
from .input_handler import AsyncKeyboardInput


# Configuration Constants
POLL_INTERVAL = 10  # Background polling frequency (seconds)
ENVOYER_STATIC_DURATION = 5  # Static display duration for Envoyer release version
FOOTBALL_PER_MATCH_DURATION = 15  # Display duration per football match
TRAINS_DISPLAY_DURATION = 60  # Train display duration (fixed, live updating)
SCROLL_SPEED = 50  # Scrolling text speed
SCROLL_CHAR_WIDTH_EST = 6  # Estimated character width for scroll duration calculation
LOGO_SCROLL_SPEED = 2  # Logo animation scroll speed (pixels per frame)
LOGO_FRAME_DELAY = 0.05  # Delay between logo animation frames (seconds)
AUTO_TRAIN_ROUTE_INDEX = 1  # Index of predefined train route to monitor (PAD-TWY)
ENVOYER_PRIORITY_STATES = ["deploying", "building", "uploading", "pending"]  # States that trigger priority interrupt


class AutoModeOrchestrator:
    """
    Orchestrates automatic cycling through display modes with priority interrupts.
    
    This class manages the complete auto mode experience including:
    - Parallel background polling of all data sources
    - Intelligent mode cycling with completion-based timing
    - Priority interrupt system (Envoyer deployment > Train delays > Normal cycle)
    - Logo transitions between modes
    - User input handling (quit)
    """
    
    def __init__(self, client: WebSocketDisplayClient, verbose: bool = False):
        """
        Initialize the Auto Mode Orchestrator.
        
        Args:
            client: WebSocket client for display communication
            verbose: Enable verbose logging output
        """
        self.client = client
        self.verbose = verbose
        self.running = False
        self.current_mode = None
        self.logo_index = 0
        self.logos: List[Path] = []
        self.envoyer_data: Optional[Dict] = None
        self.football_data: Optional[List[Dict]] = None
        self.trains_data: Optional[List[Dict]] = None
        self.quote_data: Optional[Dict] = None
        self.last_train_delay_state: Optional[str] = None
        self.keyboard: Optional[AsyncKeyboardInput] = None
    
    async def background_polling(self):
        """Background task that polls all data sources in parallel."""
        from .envoyer_app import EnvoyerApp
        from .football_app import get_live_pl_matches
        from .trains_app import get_train_departures, PREDEFINED_ROUTES
        from .quote_source import fetch_quote
        
        envoyer_app = EnvoyerApp(self.client, verbose=self.verbose)
        
        while self.running:
            try:
                if self.verbose:
                    print(f"[Auto] Starting poll cycle...", flush=True)
                
                # Fetch all data in parallel
                results = await asyncio.gather(
                    asyncio.to_thread(envoyer_app.get_envoyer_status),
                    asyncio.to_thread(get_live_pl_matches),
                    asyncio.to_thread(get_train_departures, 
                                    PREDEFINED_ROUTES[AUTO_TRAIN_ROUTE_INDEX][0],
                                    PREDEFINED_ROUTES[AUTO_TRAIN_ROUTE_INDEX][1]),
                    fetch_quote(),
                    return_exceptions=True
                )
                
                if self.verbose:
                    print(f"[Auto] Poll results received:")
                    for i, result in enumerate(results):
                        source = ["Envoyer", "Football", "Trains", "Quote"][i]
                        if isinstance(result, Exception):
                            print(f"  {source}: ERROR - {type(result).__name__}: {result}")
                        else:
                            print(f"  {source}: {type(result).__name__} = {result}")
                
                # Update cached data (only if not exception)
                if not isinstance(results[0], Exception) and results[0] is not None:
                    self.envoyer_data = results[0]
                    if self.verbose:
                        print(f"[Auto] Updated envoyer_data")
                if not isinstance(results[1], Exception) and results[1] is not None:
                    self.football_data = results[1]
                    if self.verbose:
                        print(f"[Auto] Updated football_data ({len(results[1])} matches)")
                if not isinstance(results[2], Exception) and results[2] is not None:
                    self.trains_data = results[2]
                    if self.verbose:
                        print(f"[Auto] Updated trains_data ({len(results[2])} trains)")
                if not isinstance(results[3], Exception) and results[3] is not None:
                    self.quote_data = results[3]
                    if self.verbose:
                        print(f"[Auto] Updated quote_data")
                
                if self.verbose:
                    print(f"[Auto] Poll complete - Envoyer: {bool(self.envoyer_data)}, "
                          f"Football: {len(self.football_data) if self.football_data else 0}, "
                          f"Trains: {len(self.trains_data) if self.trains_data else 0}, "
                          f"Quote: {bool(self.quote_data)}")
                
            except Exception as e:
                if self.verbose:
                    print(f"[Auto] Polling error: {e}")
                    import traceback
                    traceback.print_exc()
            
            await asyncio.sleep(POLL_INTERVAL)
    
    def is_envoyer_deploying(self) -> bool:
        """Check if Envoyer is in a deploying state."""
        if not self.envoyer_data:
            return False
        status = self.envoyer_data.get("status", "").lower()
        return any(state in status for state in ENVOYER_PRIORITY_STATES)
    
    def has_train_delays(self) -> bool:
        """Check if any trains have delays or cancellations."""
        if not self.trains_data:
            return False
        for train in self.trains_data:
            if train.get("is_cancelled", False) or train.get("delay_minutes", 0) > 0:
                return True
        return False
    
    def get_train_delay_state(self) -> Optional[str]:
        """Get a hash string of current train delay state."""
        if not self.has_train_delays():
            return None
        
        delayed = []
        for train in self.trains_data:
            if train.get("is_cancelled"):
                delayed.append(f"{train.get('destination', 'UNK')}:CANCELLED")
            elif train.get("delay_minutes", 0) > 0:
                delayed.append(f"{train.get('destination', 'UNK')}:{train['delay_minutes']}min")
        
        return "|".join(sorted(delayed))
    
    def estimate_scroll_duration(self, text: str) -> int:
        """Estimate how long it takes to scroll text across display."""
        text_width = len(text) * SCROLL_CHAR_WIDTH_EST
        total_distance = text_width + 64  # Display width
        duration = (total_distance / SCROLL_SPEED) + 3  # Add safety margin
        return int(duration)
    
    def get_mode_duration(self, mode: str) -> int:
        """Get the duration for a specific mode."""
        if mode == "envoyer":
            if not self.envoyer_data:
                return ENVOYER_STATIC_DURATION
            # Static duration + scroll duration
            full_text = self.build_envoyer_scroll_text(self.envoyer_data)
            return ENVOYER_STATIC_DURATION + self.estimate_scroll_duration(full_text)
        
        elif mode == "football":
            # Handled separately in display logic
            if not self.football_data:
                return 0
            return FOOTBALL_PER_MATCH_DURATION * len(self.football_data)
        
        elif mode == "trains":
            return TRAINS_DISPLAY_DURATION
        
        elif mode == "quote":
            if not self.quote_data:
                return 10
            quote_text = self.format_quote(self.quote_data)
            return self.estimate_scroll_duration(quote_text)
        
        return 10  # Fallback
    
    def load_logos(self):
        """Load all BMP logos from the logos directory."""
        logos_dir = Path(__file__).parent / "data" / "logos"
        if not logos_dir.exists():
            if self.verbose:
                print("[Auto] Logos directory not found")
            return
        
        self.logos = sorted(logos_dir.glob("*.bmp"))
        if self.verbose:
            print(f"[Auto] Loaded {len(self.logos)} logo(s)")
    
    async def animate_logo_transition(self):
        """Animate a logo scrolling across the display."""
        if not self.logos:
            self.load_logos()
        
        if not self.logos:
            # No logos - brief pause instead
            await asyncio.sleep(0.5)
            return
        
        # Pick next logo
        logo_path = self.logos[self.logo_index]
        self.logo_index = (self.logo_index + 1) % len(self.logos)
        
        try:
            logo_img = Image.open(logo_path)
            logo_width = logo_img.width
            
            # Animate from right to left
            for x in range(64, -logo_width, -LOGO_SCROLL_SPEED):
                # Create black background
                frame = Image.new("RGB", (64, 20), color=(0, 0, 0))
                # Paste logo at current position
                frame.paste(logo_img, (x, 0))
                
                # Save to temp file and send
                with tempfile.NamedTemporaryFile(suffix=".bmp", delete=False) as tmp:
                    frame.save(tmp.name, format="BMP")
                    tmp_path = tmp.name
                
                try:
                    await self.client.send_image(tmp_path)
                finally:
                    os.unlink(tmp_path)
                
                # Check for quit
                if self.keyboard and self.keyboard.get_key() == 'QUIT':
                    self.running = False
                    return
                
                await asyncio.sleep(LOGO_FRAME_DELAY)
        
        except Exception as e:
            if self.verbose:
                print(f"[Auto] Logo animation error: {e}")
    
    def build_envoyer_scroll_text(self, data: Dict) -> str:
        """Build the full scrolling text for Envoyer."""
        return (f"{data.get('release_version', 'N/A')} / {data.get('commit', 'N/A')}: "
                f"{data.get('author', 'N/A')}: {data.get('message', 'N/A')}: "
                f"{data.get('status', 'N/A')}")
    
    def get_status_color(self, status: str) -> str:
        """Get color hex for Envoyer status."""
        status_lower = status.lower()
        if any(word in status_lower for word in ("deployed", "finished", "successful")):
            return "00ff00"
        if any(word in status_lower for word in ("failed", "error", "cancelled")):
            return "ff0000"
        if any(word in status_lower for word in ENVOYER_PRIORITY_STATES):
            return "ffaa00"
        return "ffffff"
    
    async def display_envoyer(self):
        """Display Envoyer status (static then scrolling)."""
        if not self.envoyer_data:
            await self.client.send_text("Envoyer: N/A", color="ffffff")
            await asyncio.sleep(5)
            return
        
        # Phase 1: Static release version
        release = self.envoyer_data.get("release_version", "N/A")
        status = self.envoyer_data.get("status", "")
        color = self.get_status_color(status)
        
        await self.client.send_text(release, animation=0, speed=0, color=color)
        await asyncio.sleep(ENVOYER_STATIC_DURATION)
        
        # Phase 2: Scrolling full text
        full_text = self.build_envoyer_scroll_text(self.envoyer_data)
        await self.client.send_text(full_text, animation=1, speed=SCROLL_SPEED, color=color)
        duration = self.estimate_scroll_duration(full_text)
        await asyncio.sleep(duration)
    
    async def display_envoyer_priority(self):
        """Loop Envoyer display while deploying."""
        while self.is_envoyer_deploying() and self.running:
            await self.display_envoyer()
            if self.verbose:
                print("[Auto] Envoyer still deploying, continuing priority display")
    
    async def render_football_match(self, match: Dict):
        """Render a single football match score."""
        from .football_app import create_score_image, get_team_color_hex
        
        home_team = match.get("home_team", "")
        away_team = match.get("away_team", "")
        home_color = get_team_color_hex(home_team)
        away_color = get_team_color_hex(away_team)
        
        img = create_score_image(
            home_team,
            away_team,
            match.get("home_score", 0),
            match.get("away_score", 0),
            match.get("minute", 0),
            home_color,
            away_color
        )
        
        with tempfile.NamedTemporaryFile(suffix=".bmp", delete=False) as tmp:
            img.save(tmp.name, format="BMP")
            tmp_path = tmp.name
        
        try:
            await self.client.send_image(tmp_path)
        finally:
            os.unlink(tmp_path)
    
    async def display_all_football_matches(self):
        """Display all football matches sequentially."""
        if not self.football_data:
            return
        
        for i, match in enumerate(self.football_data):
            await self.render_football_match(match)
            
            # Display for duration, checking for interrupts
            for _ in range(FOOTBALL_PER_MATCH_DURATION):
                # Check for CRITICAL priority
                if self.is_envoyer_deploying():
                    return
                
                # Check for quit
                if self.keyboard and self.keyboard.get_key() == 'QUIT':
                    self.running = False
                    return
                
                await asyncio.sleep(1)
    
    async def display_trains(self):
        """Display train departure board with scrolling animation."""
        from .trains_app import create_train_display_image, PREDEFINED_ROUTES, _build_calling_text_from_dep
        
        from_code, to_code, _ = PREDEFINED_ROUTES[AUTO_TRAIN_ROUTE_INDEX]
        
        if not self.trains_data:
            await self.client.send_text("No trains", color="ff0000")
            await asyncio.sleep(5)
            return
        
        # Build the calling text to calculate scroll length
        base_calling_text = _build_calling_text_from_dep(
            self.trains_data[0], 
            f"{from_code.upper()} TO {to_code.upper()}"
        )
        
        # Calculate scroll parameters
        scroll_window = 18
        scroll_len = len(base_calling_text) + scroll_window
        scroll_frames = scroll_len if scroll_len > scroll_window else 1
        frame_sleep = 0.2
        
        # Animate the scrolling for the duration
        scroll_offset = 0
        start_time = asyncio.get_event_loop().time()
        
        while asyncio.get_event_loop().time() - start_time < TRAINS_DISPLAY_DURATION:
            # Check for interrupts
            if self.is_envoyer_deploying():
                return
            if self.keyboard and self.keyboard.get_key() == 'QUIT':
                self.running = False
                return
            
            # Create frame with current scroll offset
            img = create_train_display_image(
                self.trains_data,
                from_code,
                to_code,
                calling_text=base_calling_text,
                scroll_offset=scroll_offset if scroll_frames > 1 else 0,
                scroll_window=scroll_window,
            )
            
            with tempfile.NamedTemporaryFile(suffix=".bmp", delete=False) as tmp:
                img.save(tmp.name, format="BMP")
                tmp_path = tmp.name
            
            try:
                await self.client.send_image(tmp_path)
            finally:
                os.unlink(tmp_path)
            
            # Advance scroll offset
            scroll_offset = (scroll_offset + 1) % (scroll_frames if scroll_frames > 1 else 1)
            
            await asyncio.sleep(frame_sleep)
    
    async def display_trains_priority(self):
        """Display trains for 60 seconds (priority mode)."""
        await self.display_trains()
    
    def format_quote(self, quote: Dict) -> str:
        """Format quote with author."""
        return f'"{quote.get("content", "")}" - {quote.get("author", "Unknown")}'
    
    async def display_quote(self):
        """Display scrolling quote."""
        if not self.quote_data:
            # Try fetching now
            from .quote_source import fetch_quote
            self.quote_data = await fetch_quote()
        
        quote_text = self.format_quote(self.quote_data)
        duration = self.estimate_scroll_duration(quote_text)
        
        await self.client.send_text(quote_text, animation=1, speed=SCROLL_SPEED, 
                                    color="00ffff", font="CUSONG")
        await asyncio.sleep(duration)
    
    async def render_mode(self, mode: str):
        """Dispatch to appropriate mode renderer."""
        if self.verbose:
            print(f"[Auto] Rendering mode: {mode}")
        
        if mode == "envoyer":
            await self.display_envoyer()
        elif mode == "football":
            await self.display_all_football_matches()
        elif mode == "trains":
            await self.display_trains()
        elif mode == "quote":
            await self.display_quote()
    
    async def display_mode_with_interrupt(self, mode: str) -> bool:
        """
        Display a mode, checking for interrupts.
        Returns True if interrupted, False if completed normally.
        """
        duration = self.get_mode_duration(mode)
        if self.verbose:
            print(f"[Auto] Mode {mode} duration: {duration}s")
        
        # Football and Trains handle their own timing and interrupts
        if mode == "football":
            await self.display_all_football_matches()
            return False
        
        if mode == "trains":
            await self.display_trains()
            return False
        
        # Render the mode
        await self.render_mode(mode)
        
        # Wait for duration or interrupt
        for _ in range(duration):
            # Check for CRITICAL priority
            if self.is_envoyer_deploying():
                if self.verbose:
                    print("[Auto] Interrupted by Envoyer deployment")
                return True
            
            # Check for quit
            if self.keyboard and self.keyboard.get_key() == 'QUIT':
                self.running = False
                return True
            
            await asyncio.sleep(1)
        
        return False
    
    async def run(self, keyboard: AsyncKeyboardInput):
        """Main run loop for auto mode."""
        self.keyboard = keyboard
        self.running = True
        last_train_delay_state = None
        
        if self.verbose:
            print("[Auto] Starting auto mode run loop...")
            print(f"[Auto] self.running = {self.running}")
        
        # Start background polling
        if self.verbose:
            print("[Auto] Creating background polling task...")
        poll_task = asyncio.create_task(self.background_polling())
        if self.verbose:
            print(f"[Auto] Polling task created: {poll_task}")
            print("[Auto] Waiting for initial data poll...")
        
        # Wait for initial poll to complete (give it a few seconds)
        await asyncio.sleep(5)
        
        if self.verbose:
            print(f"[Auto] Initial poll complete. Data status:")
            print(f"  Envoyer: {bool(self.envoyer_data)}")
            print(f"  Football: {len(self.football_data) if self.football_data else 0}")
            print(f"  Trains: {len(self.trains_data) if self.trains_data else 0}")
            print(f"  Quote: {bool(self.quote_data)}")
        
        
        try:
            while self.running:
                # Priority 1: Envoyer deploying
                if self.is_envoyer_deploying():
                    if self.verbose:
                        print("[Auto] PRIORITY 1: Envoyer deploying")
                    await self.display_envoyer_priority()
                    await self.animate_logo_transition()
                    continue
                
                # Priority 2: Train delays (only if state changed)
                current_delay_state = self.get_train_delay_state()
                if current_delay_state and current_delay_state != last_train_delay_state:
                    if self.verbose:
                        print(f"[Auto] PRIORITY 2: Train delays changed - {current_delay_state}")
                    last_train_delay_state = current_delay_state
                    await self.display_trains_priority()
                    await self.animate_logo_transition()
                    continue
                
                # Clear delay state if no longer delayed
                if not current_delay_state:
                    last_train_delay_state = None
                
                # Normal cycle
                modes = ["envoyer", "football", "trains", "quote"]
                for mode in modes:
                    # Skip football if no data
                    if mode == "football" and not self.football_data:
                        continue
                    
                    # Display mode with interrupt checking
                    interrupted = await self.display_mode_with_interrupt(mode)
                    if interrupted:
                        break
                    
                    # Animate logo transition
                    await self.animate_logo_transition()
                    
                    # Check for quit
                    if self.keyboard.get_key() == 'QUIT':
                        self.running = False
                        break
        
        finally:
            poll_task.cancel()
            try:
                await poll_task
            except asyncio.CancelledError:
                pass
