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
        
        from .envoyer_app import EnvoyerApp
        from .football_app import FootballApp
        from .trains_app import TrainsApp
        from .quote_app import QuoteApp
        
        self.envoyer_app = EnvoyerApp(client, verbose=verbose)
        self.football_app = FootballApp(client, verbose=verbose)
        self.trains_app = TrainsApp(client, verbose=verbose)
        self.quote_app = QuoteApp(client, verbose=verbose)
    
    async def background_polling(self):
        """Background task that polls all data sources in parallel."""
        from .football_app import get_live_pl_matches
        from .trains_app import get_train_departures, PREDEFINED_ROUTES
        from .quote_source import fetch_quote
        
        while self.running:
            try:
                if self.verbose:
                    print(f"[Auto] Starting poll cycle...", flush=True)
                
                # Fetch all data in parallel
                results = await asyncio.gather(
                    asyncio.to_thread(self.envoyer_app.get_envoyer_status),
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
        """Get a hash string of current train delay state.
        
        Only tracks which trains are delayed/cancelled, not exact delay amounts.
        This prevents re-triggering priority mode when delay minutes tick down.
        """
        if not self.has_train_delays():
            return None
        
        delayed = []
        for train in self.trains_data:
            dest = train.get('destination', 'UNK')
            if train.get("is_cancelled"):
                delayed.append(f"{dest}:CANCELLED")
            elif train.get("delay_minutes", 0) > 0:
                # Only track that train is delayed, not exact minutes
                delayed.append(f"{dest}:DELAYED")
        
        return "|".join(sorted(delayed))
    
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
            await asyncio.sleep(0.5)
            return
        
        logo_path = self.logos[self.logo_index]
        self.logo_index = (self.logo_index + 1) % len(self.logos)
        
        try:
            logo_img = Image.open(logo_path)
            logo_width = logo_img.width
            
            for x in range(64, -logo_width, -LOGO_SCROLL_SPEED):
                frame = Image.new("RGB", (64, 20), color=(0, 0, 0))
                frame.paste(logo_img, (x, 0))
                
                with tempfile.NamedTemporaryFile(suffix=".bmp", delete=False) as tmp:
                    frame.save(tmp.name, format="BMP")
                    tmp_path = tmp.name
                
                try:
                    await self.client.send_image(tmp_path)
                finally:
                    os.unlink(tmp_path)
                
                if self.keyboard and self.keyboard.get_key() == 'QUIT':
                    self.running = False
                    return
                
                await asyncio.sleep(LOGO_FRAME_DELAY)
        
        except Exception as e:
            if self.verbose:
                print(f"[Auto] Logo animation error: {e}")
    
    async def display_envoyer(self):
        """Display Envoyer status using EnvoyerApp.display_once()."""
        await self.envoyer_app.display_once(status_data=self.envoyer_data, keyboard=self.keyboard, interrupt_check=None)
    
    async def display_envoyer_priority(self):
        """Loop Envoyer display while deploying."""
        while self.is_envoyer_deploying() and self.running:
            await self.display_envoyer()
            if self.verbose:
                print("[Auto] Envoyer still deploying, continuing priority display")
    
    async def render_football_match(self, match: Dict):
        """Render a single football match score using FootballApp.display_once()."""
        await self.football_app.display_once(match, keyboard=self.keyboard, duration=FOOTBALL_PER_MATCH_DURATION, interrupt_check=self.is_envoyer_deploying)
    
    async def display_all_football_matches(self):
        """Display all football matches sequentially."""
        if not self.football_data:
            return
        
        for match in self.football_data:
            if self.is_envoyer_deploying():
                return
            if self.keyboard and self.keyboard.get_key() == 'QUIT':
                self.running = False
                return
            
            await self.football_app.display_once(match, keyboard=self.keyboard, duration=FOOTBALL_PER_MATCH_DURATION, interrupt_check=self.is_envoyer_deploying)
    
    async def display_trains(self):
        """Display train departure board using TrainsApp.display_once()."""
        from .trains_app import PREDEFINED_ROUTES
        
        from_code, to_code, _ = PREDEFINED_ROUTES[AUTO_TRAIN_ROUTE_INDEX]
        
        await self.trains_app.display_once(
            from_code,
            to_code,
            departures=self.trains_data,
            keyboard=self.keyboard,
            duration=TRAINS_DISPLAY_DURATION,
            interrupt_check=self.is_envoyer_deploying
        )
    
    async def display_trains_priority(self):
        """Display trains for 60 seconds (priority mode)."""
        await self.display_trains()
    
    async def display_quote(self):
        """Display scrolling quote using QuoteApp.display_quote()."""
        await self.quote_app.display_quote(quote_data=self.quote_data, keyboard=self.keyboard)
    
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
        if self.verbose:
            print(f"[Auto] Displaying mode: {mode}")
        
        # All modes now handle their own timing and interrupts via keyboard parameter
        await self.render_mode(mode)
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
                if self.verbose:
                    print(f"[Auto] Train delay check: current={current_delay_state}, last={last_train_delay_state}")
                
                if current_delay_state and current_delay_state != last_train_delay_state:
                    if self.verbose:
                        print(f"[Auto] PRIORITY 2: Train delays changed - {current_delay_state}")
                    last_train_delay_state = current_delay_state
                    await self.display_trains_priority()
                    await self.animate_logo_transition()
                    if self.verbose:
                        print("[Auto] Train priority display complete, continuing to normal cycle")
                    continue
                
                # Clear delay state if no longer delayed
                if not current_delay_state:
                    if self.verbose and last_train_delay_state is not None:
                        print("[Auto] Train delays cleared")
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
