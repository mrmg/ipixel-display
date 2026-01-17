# Auto Mode Implementation Plan

## Overview

**Auto Mode** cycles through data sources with company logo transitions, plus priority-based interruption for critical events.

**Core Concept**:
- **Normal Cycle**: Envoyer → Football (if live) → Trains → Quote → repeat
- **Priority Interrupt**: If Envoyer deployment starts during any mode, immediately switch to Envoyer
- **Logo Transitions**: Between each mode change, animate company logo scrolling right-to-left
- **Background Polling**: Continuously poll all data sources to detect priority changes

---

## Priority System

### Priority Levels

| Priority | Source | Trigger Condition | Behavior |
|----------|--------|-------------------|----------|
| **1 (CRITICAL)** | Envoyer Deploying | Status in `["Deploying", "Building", "Uploading", "Pending"]` | **Interrupts any mode immediately**. Display Envoyer until status returns to "Finished". |
| **2 (HIGH)** | Train Delayed/Cancelled | Any train has `delay_minutes > 0` OR `is_cancelled == true` | **Interrupts lower priority modes**. Display Trains once, then resume normal cycle. Re-interrupts if delay changes. |
| **3 (NORMAL)** | Cycle Modes | Envoyer finished, Football, Quote | Fixed rotation. Each displays until content completes (duration calculated dynamically). |

### Priority Hierarchy

- **Envoyer deploying** interrupts everything (Trains, Football, Quote)
- **Train delays** interrupt normal cycle (Football, Quote) but NOT Envoyer
- **Normal cycle** runs when no priority conditions active

### Interrupt Logic Examples

**Example 1: Envoyer Priority**
```
1. Currently displaying: Football scores (15 seconds in)
2. Background poll detects: Envoyer status changed to "Deploying"
3. Action: Immediately interrupt Football, animate logo, switch to Envoyer
4. Display: Envoyer status until it returns to "Finished"
5. Resume: Continue normal cycle from next mode
```

**Example 2: Train Delay Priority**
```
1. Currently displaying: Quote of the Day (10 seconds in)
2. Background poll detects: Train delay detected (delay_minutes = 5)
3. Action: Immediately interrupt Quote, animate logo, switch to Trains
4. Display: Train status for 60s (normal trains duration)
5. Resume: Continue normal cycle from next mode
6. Later: If delay changes (increases/decreases/new train delayed), interrupt again
```

**Example 3: Both Priorities Active**
```
1. Currently displaying: Trains (delayed)
2. Background poll detects: Envoyer status changed to "Deploying"
3. Action: Envoyer priority overrides Train priority, switch to Envoyer
4. Display: Envoyer until finished (CRITICAL priority - stays until resolved)
5. Resume: Continue normal cycle (train delay already shown, won't re-interrupt unless delay changes)
```

---

## Cycle Flow

### Normal Operation (No Priority Active)

```
┌─────────────┐
│   Envoyer   │  Static 5s + scrolling text (calculated duration)
│  (finished) │
└──────┬──────┘
       │
       ▼
┌─────────────┐
│    Logo     │  2-3s animation (scroll right-to-left)
│  Transition │
└──────┬──────┘
       │
       ▼
┌─────────────┐
│  Football   │  15s per match × number of live matches
│   (live)    │  (if live matches exist, else skip)
└──────┬──────┘
       │
       ▼
┌─────────────┐
│    Logo     │  2-3s animation
│  Transition │
└──────┬──────┘
       │
       ▼
┌─────────────┐
│   Trains    │  60s (live updating display)
└──────┬──────┘
       │
       ▼
┌─────────────┐
│    Logo     │  2-3s animation
│  Transition │
└──────┬──────┘
       │
       ▼
┌─────────────┐
│    Quote    │  Scrolling text (calculated duration)
│  of the Day │
└──────┬──────┘
       │
       ▼
┌─────────────┐
│    Logo     │  2-3s animation
│  Transition │
└──────┬──────┘
       │
       └──────> (repeat from Envoyer)
```

### Priority Interrupt Flows

**Priority 1: Envoyer Deploying**
```
Any Mode (displaying)
       │
       │ Background poll detects:
       │ Envoyer status = "Deploying"
       │
       ▼
┌─────────────┐
│    Logo     │  Immediate transition
│  Transition │
└──────┬──────┘
       │
       ▼
┌─────────────┐
│   Envoyer   │  Display until status = "Finished"
│ (deploying) │  (could be 2 mins, 10 mins, etc.)
└──────┬──────┘
       │
       │ Status returns to "Finished"
       │
       ▼
Resume normal cycle from next mode
```

**Priority 2: Train Delayed/Cancelled**
```
Normal Mode (Football or Quote)
       │
       │ Background poll detects:
       │ Train delay_minutes > 0 OR is_cancelled
       │ AND delay state changed since last interrupt
       │
       ▼
┌─────────────┐
│    Logo     │  Immediate transition
│  Transition │
└──────┬──────┘
       │
       ▼
┌─────────────┐
│   Trains    │  Display for 60s (normal duration)
│  (delayed)  │  (showing delay/cancelled status)
└──────┬──────┘
       │
       │ Completed trains display
       │
       ▼
Resume normal cycle from next mode
       │
       │ If delay changes later
       │ (different delay_minutes or new train delayed)
       │
       └──────> Interrupt again and show updated status
```

---

## Architecture

### File Structure

```
src/ipixel_display/
├── auto_mode.py              # AutoModeOrchestrator class
├── quote_source.py           # Quote fetching and display
├── menu.py                   # MODIFIED: Add <AUTO> top-level item
└── data/
    └── logos/                # Logo BMP files for transitions
        ├── logo1.bmp         # 64x20 recommended
        ├── logo2.bmp
        └── logo3.bmp
```

### Class Structure

```python
class AutoModeOrchestrator:
    """
    Manages auto mode cycling with priority interruption.
    """
    
    # Configuration
    display_duration = 30  # DEPRECATED - now calculated per mode based on content completion
    poll_interval = 10     # seconds between background polls
    
    # State
    current_mode: str
    cycle_index: int
    logo_index: int
    
    # Cached data from background polling
    envoyer_data: Optional[Dict]
    football_data: Optional[List]
    trains_data: Optional[List]
    quote_data: Optional[Dict]
    
    # Main methods
    async def run(keyboard):
        """Main entry point. Starts background polling and display loop."""
        
    async def background_polling():
        """Continuously poll all data sources every poll_interval seconds."""
        
    async def display_cycle():
        """Main display loop with priority checking."""
        
    async def display_mode(mode: str, duration: int) -> bool:
        """Display mode for duration, checking for interrupt. Returns True if interrupted."""
        
    async def animate_logo_transition():
        """Scroll next company logo right-to-left."""
        
    def is_envoyer_deploying() -> bool:
        """Check if Envoyer priority condition (Priority 1) is active."""
    
    def has_train_delays() -> bool:
        """Check if any train is delayed/cancelled (Priority 2)."""
```

### Main Loop Logic

```python
async def run(self, keyboard):
    # Start background polling task
    poll_task = asyncio.create_task(self.background_polling())
    
    # Track last known train delay state to detect changes
    last_train_delay_state = None
    
    try:
        while self.running:
            # Priority 1 check: Is Envoyer deploying? (CRITICAL - loop until resolved)
            if self.is_envoyer_deploying():
                await self.display_envoyer_priority()
                await self.animate_logo_transition()
                continue  # Stay in this loop until Envoyer finishes
            
            # Priority 2 check: Are trains delayed? (HIGH - show once if state changed)
            current_train_delay_state = self.get_train_delay_state()
            if current_train_delay_state and current_train_delay_state != last_train_delay_state:
                await self.display_trains_priority()
                await self.animate_logo_transition()
                last_train_delay_state = current_train_delay_state
                continue  # Resume normal cycle after showing
            
            # Clear delay state if no longer delayed
            if not current_train_delay_state:
                last_train_delay_state = None
            
            # Normal cycle: Envoyer → Football → Trains → Quote
            modes = ["envoyer", "football", "trains", "quote"]
            
            for mode in modes:
                # Skip football if no live matches
                if mode == "football" and not self.football_data:
                    continue
                
                # Display mode with interrupt checking
                interrupted = await self.display_mode_with_interrupt(mode)
                
                if interrupted:
                    # Priority detected, break out of cycle
                    break
                
                # Logo transition after successful mode display
                await self.animate_logo_transition()
                
                # Check for user quit
                if not self.running:
                    break
    
    finally:
        poll_task.cancel()


def get_train_delay_state(self) -> Optional[str]:
    """
    Get a hash of current train delay state to detect changes.
    Returns None if no delays, otherwise a string representing delay state.
    """
    if not self.has_train_delays():
        return None
    
    # Build state string from delayed trains
    delay_info = []
    for dep in self.trains_data or []:
        if dep.get("is_cancelled"):
            delay_info.append(f"{dep.get('destination', '?')}:CANCELLED")
        elif dep.get("delay_minutes", 0) > 0:
            delay_info.append(f"{dep.get('destination', '?')}:{dep.get('delay_minutes')}min")
    
    return "|".join(sorted(delay_info)) if delay_info else None


async def display_mode_with_interrupt(self, mode: str) -> bool:
    """
    Display mode until content completes, checking for priority interrupt every second.
    Returns True if interrupted, False if completed normally.
    """
    # Calculate how long to display this mode based on content
    duration = self.get_mode_duration(mode)
    
    if self.verbose:
        print(f"Displaying {mode} for {duration}s (content-based duration)")
    
    # Render initial frame for this mode
    await self.render_mode(mode)
    
    # For football, track if we need to cycle through multiple matches
    if mode == "football" and self.football_data:
        await self.display_all_football_matches()
        return False  # Completed normally
    
    # Display for calculated duration, checking for interrupt every second
    for elapsed in range(duration):
        # Check for Priority 1: Envoyer deploying (highest - always interrupts)
        if self.is_envoyer_deploying():
            if self.verbose:
                print(f"Envoyer priority interrupt detected during {mode}")
            return True  # Interrupted
        
        # Check for Priority 2: Train delay STATE CHANGE (only interrupts normal modes)
        # Note: We don't interrupt here for train delays - main loop handles that
        # This is because train delays show once and resume, not loop until resolved
        
        # Check for user quit
        key = self.keyboard.get_key()
        if key == "QUIT":
            self.running = False
            return True
        
        # Update display for live modes (trains updates every second)
        if mode == "trains" and elapsed % 1 == 0:
            await self.update_trains_display()
        
        await asyncio.sleep(1)
    
    return False  # Completed normally


def get_mode_duration(self, mode: str) -> int:
    """
    Calculate how long to display a mode based on content completion.
    
    - Envoyer: Static (5s) + scrolling text duration
    - Football: 15s × number of matches (handled separately in display_all_football_matches)
    - Trains: Fixed 60s (live updating)
    - Quote: Scrolling duration based on text length
    """
    if mode == "envoyer":
        if self.envoyer_data:
            # Static version display
            static_duration = 5
            
            # Calculate scrolling text duration
            full_text = self.build_envoyer_scroll_text(self.envoyer_data)
            scroll_duration = self.estimate_scroll_duration(full_text)
            
            return static_duration + scroll_duration
        return 10  # Fallback
    
    elif mode == "football":
        # Handled in display_all_football_matches - each match shown for 15s
        if self.football_data:
            return 15 * len(self.football_data)
        return 0  # Skip if no data
    
    elif mode == "trains":
        # Live updating display - fixed duration
        return 60
    
    elif mode == "quote":
        if self.quote_data:
            quote_text = self.format_quote(self.quote_data)
            return self.estimate_scroll_duration(quote_text)
        return 20  # Fallback


def estimate_scroll_duration(self, text: str) -> int:
    """
    Estimate how long scrolling text takes to complete.
    
    Conservative estimate assuming ~6 pixels per character for CUSONG font.
    Formula: (text_width + display_width) / scroll_speed + margin
    """
    # Estimate text width (6 pixels per char is conservative for CUSONG)
    text_width_estimate = len(text) * 6
    display_width = 64
    
    # Total distance to scroll = text width + display width (to scroll completely off)
    total_distance = text_width_estimate + display_width
    
    # Duration = distance / speed (speed=50 pixels/sec typically)
    duration_seconds = (total_distance / 50) + 3  # Add 3s safety margin
    
    return int(duration_seconds)


async def display_all_football_matches(self) -> None:
    """
    Display all live football matches, 15 seconds each.
    Checks for CRITICAL priority (Envoyer) interrupts between matches.
    """
    for idx, match in enumerate(self.football_data):
        if self.verbose:
            print(f"Showing match {idx+1}/{len(self.football_data)}")
        
        # Render this match
        await self.render_football_match(match)
        
        # Display for 15 seconds, checking for interrupts
        for _ in range(15):
            # Only check for CRITICAL priority (Envoyer deploying)
            # Train delays don't interrupt mid-display - they trigger at cycle boundaries
            if self.is_envoyer_deploying():
                return  # Interrupt - exit early
            
            key = self.keyboard.get_key()
            if key == "QUIT":
                self.running = False
                return
            
            await asyncio.sleep(1)


async def background_polling(self):
    """Poll all data sources continuously."""
    while self.running:
        try:
            # Poll all sources in parallel
            results = await asyncio.gather(
                fetch_envoyer(),
                fetch_football(),
                fetch_trains(),
                fetch_quote(),
                return_exceptions=True
            )
            
            # Update cached data
            self.envoyer_data = results[0] if not isinstance(results[0], Exception) else None
            self.football_data = results[1] if not isinstance(results[1], Exception) else None
            self.trains_data = results[2] if not isinstance(results[2], Exception) else None
            self.quote_data = results[3] if not isinstance(results[3], Exception) else None
            
            if self.verbose:
                print(f"Polled data sources: Envoyer={bool(self.envoyer_data)}, "
                      f"Football={len(self.football_data) if self.football_data else 0}, "
                      f"Trains={bool(self.trains_data)}, Quote={bool(self.quote_data)}")
        
        except Exception as e:
            if self.verbose:
                print(f"Polling error: {e}")
        
        await asyncio.sleep(self.poll_interval)


def is_envoyer_deploying(self) -> bool:
    """Check if Envoyer is in deploying state (Priority 1 condition)."""
    if not self.envoyer_data:
        return False
    
    status = self.envoyer_data.get("status", "").lower()
    
    # Priority 1 states: deploying, building, uploading, pending
    priority_states = ["deploying", "building", "uploading", "pending"]
    
    return any(state in status for state in priority_states)


def has_train_delays(self) -> bool:
    """Check if any train is delayed or cancelled (Priority 2 condition)."""
    if not self.trains_data:
        return False
    
    # Check if any departure has delays or cancellations
    for dep in self.trains_data:
        # Check cancellation flag
        if dep.get("is_cancelled"):
            return True
        
        # Check delay minutes
        delay_mins = dep.get("delay_minutes", 0)
        if delay_mins > 0:
            return True
    
    return False
```

---

## Logo Transition Animation

### Implementation

```python
async def animate_logo_transition(self):
    """Scroll company logo from right to left as transition effect."""
    
    # Load logos if not already loaded
    if not self.logos:
        self.load_logos()
    
    # Skip if no logos found
    if not self.logos:
        await asyncio.sleep(0.5)  # Brief pause instead
        return
    
    # Pick next logo from rotation
    logo_path = self.logos[self.logo_index]
    self.logo_index = (self.logo_index + 1) % len(self.logos)
    
    # Load logo image
    logo_img = Image.open(logo_path)
    logo_width = logo_img.width
    
    # Create animation frames: scroll from right edge to left edge
    # Start: x=64 (just off-screen right)
    # End: x=-logo_width (fully off-screen left)
    # Step: 2 pixels per frame
    
    for x in range(64, -logo_width, -2):
        # Create black background
        frame = Image.new('RGB', (64, 20), color=(0, 0, 0))
        
        # Paste logo at current x position
        frame.paste(logo_img, (x, 0))
        
        # Send frame to display
        with tempfile.NamedTemporaryFile(suffix=".bmp", delete=False) as tmp:
            frame.save(tmp.name, format='BMP')
            tmp_path = tmp.name
        
        try:
            await self.client.send_image(tmp_path)
        finally:
            try:
                os.unlink(tmp_path)
            except FileNotFoundError:
                pass
        
        # Check for user quit during animation
        key = self.keyboard.get_key()
        if key == "QUIT":
            self.running = False
            break
        
        # Frame delay (50ms = ~20fps)
        await asyncio.sleep(0.05)


def load_logos(self):
    """Load all BMP files from data/logos/ directory."""
    logos_dir = Path(__file__).parent / "data" / "logos"
    
    if not logos_dir.exists():
        if self.verbose:
            print(f"Logos directory not found: {logos_dir}")
        self.logos = []
        return
    
    # Find all .bmp files
    self.logos = sorted(logos_dir.glob("*.bmp"))
    
    if self.verbose:
        print(f"Loaded {len(self.logos)} logo(s): {[l.name for l in self.logos]}")
```

### Logo Specifications

- **Format**: BMP (bitmap)
- **Recommended size**: 64x20 pixels (full screen width)
- **Location**: `src/ipixel_display/data/logos/`
- **Naming**: Any `.bmp` file (e.g., `logo1.bmp`, `company_logo.bmp`)
- **Rotation**: Cycles through all logos found in directory

---

## Mode Implementations

### 1. Envoyer Mode

**Data Source**: Reuse `EnvoyerApp.get_envoyer_status()`

**Display Strategy**: 
- Show static release version (5s)
- Then show scrolling full text until scroll completes
- Duration calculated based on text length

```python
async def display_envoyer(self):
    """Display Envoyer deployment status with completion-based duration."""
    data = self.envoyer_data
    
    if not data:
        await self.client.send_text(
            "Envoyer: N/A",
            animation=0,
            speed=0,
            font="CUSONG",
            color="ffffff"
        )
        return
    
    release = data["release_version"]
    status = data["status"]
    color = self.get_status_color(status)
    
    # Phase 1: Static release version (5 seconds)
    await self.client.send_text(
        release,
        animation=0,
        speed=0,
        font="CUSONG",
        color=color
    )
    await asyncio.sleep(5)
    
    # Phase 2: Scrolling full text (until scroll completes)
    full_text = self.build_envoyer_scroll_text(data)
    scroll_duration = self.estimate_scroll_duration(full_text)
    
    await self.client.send_text(
        full_text,
        animation=1,  # Scrolling
        speed=50,
        font="CUSONG",
        color=color
    )
    await asyncio.sleep(scroll_duration)

def build_envoyer_scroll_text(self, data: dict) -> str:
    """Build scrolling text for Envoyer (reuse from EnvoyerApp)."""
    release = data["release_version"]
    commit = data["commit"]
    author = data["author"]
    message = data["message"]
    status = data["status"]
    
    return f"{release} / {commit}: {author}: {message}: {status}"

def get_status_color(self, status: str) -> str:
    """Get color for Envoyer status (reuse from EnvoyerApp)."""
    status_lower = status.lower()
    
    if any(word in status_lower for word in ("deployed", "finished", "successful")):
        return "00ff00"  # Green
    if any(word in status_lower for word in ("failed", "error", "cancelled")):
        return "ff0000"  # Red
    if any(word in status_lower for word in ("deploying", "building", "uploading", "pending")):
        return "ffaa00"  # Amber
    return "ffffff"  # White
```

### 2. Football Mode

**Data Source**: Reuse `FootballApp.get_live_pl_matches()` - **Premier League only**

**Display Strategy**:
- Show ALL live matches, 15 seconds each
- Loop through complete list before moving on

```python
async def display_football(self):
    """Display all live Premier League matches, 15s each."""
    if not self.football_data:
        return  # Skipped in cycle
    
    # Display handled by display_all_football_matches() 
    # (called from display_mode_with_interrupt)
    pass

async def render_football_match(self, match: dict):
    """Render a single football match to display."""
    home_team = match.get("home_team", "???")
    away_team = match.get("away_team", "???")
    home_score = match.get("home_score", 0)
    away_score = match.get("away_score", 0)
    minute = match.get("minute", 0)
    
    home_color = get_team_color_hex(home_team)
    away_color = get_team_color_hex(away_team)
    
    # Create score image (reuse from FootballApp)
    score_img = create_score_image(
        home_team, away_team,
        home_score, away_score,
        minute,
        home_color, away_color
    )
    
    # Send to display
    with tempfile.NamedTemporaryFile(suffix=".bmp", delete=False) as tmp:
        score_img.save(tmp.name, format='BMP')
        tmp_path = tmp.name
    
    try:
        await self.client.send_image(tmp_path)
    finally:
        try:
            os.unlink(tmp_path)
        except FileNotFoundError:
            pass
```

**Note**: Football data source already filters for Premier League (`--competition PL`) and live matches (`--status IN_PLAY`).

### 3. Trains Mode

**Data Source**: Reuse `TrainsApp.get_train_departures()`

**Default Route**: **PAD → TWY** (Paddington to Twickenham)

**Display Strategy**:
- Live updating display (60 seconds fixed)
- Updates every second with scrolling calling text

```python
async def display_trains(self):
    """Display train departures with live scrolling (60s)."""
    # Use PAD-TWY route (index 1 in PREDEFINED_ROUTES)
    from_code, to_code, _ = PREDEFINED_ROUTES[1]  # PAD-TWY
    
    departures = self.trains_data or get_train_departures(from_code, to_code)
    
    if not departures:
        await self.client.send_text(
            "No trains",
            animation=0,
            speed=0,
            font="CUSONG",
            color="ff0000"
        )
        return
    
    # Display with scrolling (simplified from TrainsApp)
    scroll_offset = 0
    
    img = create_train_display_image(
        departures,
        from_code,
        to_code,
        scroll_offset=scroll_offset
    )
    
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

async def update_trains_frame(self, elapsed: int):
    """Update trains display with scrolling animation."""
    # Increment scroll offset every second
    # (Could be called from display_mode_with_interrupt loop)
    pass
```

### 4. Quote of the Day

**Data Source**: New `quote_source.py`

```python
# quote_source.py
import aiohttp

async def fetch_quote() -> dict:
    """Fetch random quote from quotable.io API."""
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get("https://api.quotable.io/random") as resp:
                if resp.status == 200:
                    data = await resp.json()
                    return {
                        "content": data["content"],
                        "author": data["author"]
                    }
    except Exception as e:
        # Fallback quote on error
        pass
    
    # Default fallback
    return {
        "content": "The only way to do great work is to love what you do",
        "author": "Steve Jobs"
    }

# In auto_mode.py
async def display_quote(self):
    """Display random quote."""
    quote = self.quote_data
    
    if not quote:
        quote = await fetch_quote()
    
    text = f'"{quote["content"]}" - {quote["author"]}'
    
    await self.client.send_text(
        text,
        animation=1,  # Scrolling animation
        speed=50,
        font="CUSONG",
        color="00ffff"
    )
```

---

## Menu Integration

### Current Menu Structure

```
<data>
  └─ <envoy>
  └─ <foot>
      └─ <live>
      └─ <demo>
  └─ <train>
<games>
  └─ <snake>
  └─ <life>
  └─ <runner>
```

### New Simplified Menu

```
<DATA>
  └─ <envoy>
  └─ <foot>
      └─ <live>
      └─ <demo>
  └─ <train>
<GAMES>
  └─ <snake>
  └─ <life>
  └─ <runner>
<AUTO>  ← NEW: Auto mode with priority cycling
```

### Changes to `menu.py`

```python
class MenuSystem:
    def __init__(self, client: WebSocketDisplayClient, verbose: bool = False):
        # ... existing code ...
        
        # Simplified to 3 top-level items
        data_menu = MenuItem("data", "<DATA>", "00ffff", children=[
            MenuItem("envoyer", "<envoy>", "ff0000"),
            MenuItem("football", "<foot>", "00ff00", children=[
                MenuItem("football_live", "<live>", "ff0000"),
                MenuItem("football_demo", "<demo>", "00ff00"),
            ]),
            MenuItem("trains", "<train>", "0000ff"),
        ])
        
        games_menu = MenuItem("games", "<GAMES>", "ff00ff", children=[
            MenuItem("snake", "<snake>", "ffff00"),
            MenuItem("life", "<life>", "00ffff"),
            MenuItem("runner", "<runner>", "ff8800"),
        ])
        
        auto_menu = MenuItem("auto", "<AUTO>", "ff00ff")  # NEW
        
        self.items: List[MenuItem] = [data_menu, games_menu, auto_menu]
    
    async def launch_app(self, keyboard):
        current_item = self.get_current_item()
        
        # ... existing app launches ...
        
        # NEW: Auto mode
        elif current_item.name == "auto":
            from .auto_mode import AutoModeOrchestrator
            orchestrator = AutoModeOrchestrator(self.client, verbose=self.verbose)
            await orchestrator.run(keyboard)
            await self.display_current()
```

---

## Implementation Checklist

### Phase 1: Core Infrastructure
- [ ] Create `auto_mode.py` with `AutoModeOrchestrator` class
- [ ] Implement `background_polling()` method (poll all sources every 10s)
- [ ] Implement `is_envoyer_deploying()` priority check (Priority 1)
- [ ] Implement `has_train_delays()` priority check (Priority 2)
- [ ] Implement main `run()` loop with dual priority interrupt logic
- [ ] Implement `display_mode_with_interrupt()` method with both priority checks
- [ ] Add keyboard exit handling (press 'q' to return to menu)

### Phase 2: Mode Display
- [ ] Implement `display_envoyer()` (reuse `EnvoyerApp` logic)
- [ ] Implement `display_envoyer_priority()` (for Priority 1 interrupt)
- [ ] Implement `display_trains()` (reuse `TrainsApp` logic)
- [ ] Implement `display_trains_priority()` (for Priority 2 interrupt)
- [ ] Implement `display_football()` (reuse `FootballApp` logic)
- [ ] Create `quote_source.py` with `fetch_quote()` function
- [ ] Implement `display_quote()` with quotable.io API integration
- [ ] Add error handling and fallback for each mode

### Phase 3: Logo Transitions
- [ ] Create `data/logos/` directory structure
- [ ] Implement `load_logos()` method (scan for .bmp files)
- [ ] Implement `animate_logo_transition()` (right-to-left scroll)
- [ ] Test with multiple logo files
- [ ] Handle missing logos gracefully (skip animation)

### Phase 4: Menu Integration
- [ ] Modify `menu.py` to simplify structure (3 top-level items)
- [ ] Add `<AUTO>` menu item
- [ ] Wire up `AutoModeOrchestrator` launch from menu
- [ ] Test menu navigation and exit flow

### Phase 5: Testing & Polish
- [ ] Test Priority 1: Envoyer deploy interrupt during Football/Trains/Quote
- [ ] Test Priority 2: Train delay interrupt during Football/Quote
- [ ] Test Priority hierarchy: Envoyer overrides Train delays
- [ ] Test cycle flow with Football conditional (no live matches)
- [ ] Test logo rotation through multiple files
- [ ] Test background polling accuracy
- [ ] Test resume after priority clears
- [ ] Adjust display durations if needed
- [ ] Add verbose logging for debugging
- [ ] Test keyboard exit from auto mode
- [ ] Verify return to menu works correctly

---

## Configuration

### Default Values

```python
# Auto mode configuration
POLL_INTERVAL = 10         # seconds between background polls
LOGO_SCROLL_SPEED = 2      # pixels per frame
LOGO_FRAME_DELAY = 0.05    # seconds (50ms = ~20fps)

# Train route to display (index into PREDEFINED_ROUTES)
AUTO_TRAIN_ROUTE_INDEX = 1  # PAD-TWY (index 1 in PREDEFINED_ROUTES)

# Display duration behavior
# NOTE: Durations are calculated dynamically based on content completion
# - Envoyer: Static (5s) + scrolling text (calculated from length)
# - Football: 15s per match × number of live matches
# - Trains: Fixed 60s (live updating display)
# - Quote: Calculated from quote length to ensure full scroll

# Duration calculation parameters
ENVOYER_STATIC_DURATION = 5     # seconds to show static version
FOOTBALL_PER_MATCH_DURATION = 15  # seconds per match
TRAINS_DISPLAY_DURATION = 60    # seconds (live updates)
SCROLL_SPEED = 50               # pixels/second for scrolling text
SCROLL_CHAR_WIDTH_EST = 6       # estimated pixels per character (CUSONG font)

# Priority 1: Envoyer states
ENVOYER_PRIORITY_STATES = [
    "deploying",
    "building", 
    "uploading",
    "pending"
]

# Priority 2: Train delay thresholds
TRAIN_DELAY_THRESHOLD = 0      # minutes (any delay > 0 triggers priority)
TRAIN_CANCELLED_IS_PRIORITY = True
```

### Future Enhancements (Optional)

- Configuration file support (`config.yaml`)
- Adjustable display durations per mode
- Multiple train routes cycling
- Custom logo scroll speed
- Quote API fallback to local cache
- Web UI for remote control

---

## Error Handling

### Polling Failures

```python
# Background polling catches exceptions per source
try:
    envoyer_data = await fetch_envoyer()
except Exception as e:
    if verbose:
        print(f"Envoyer poll failed: {e}")
    envoyer_data = None  # Use cached data or skip
```

### Display Failures

```python
# Each mode handles missing data gracefully
if not self.football_data:
    # Skip football in cycle
    continue
```

### API Failures

```python
# Quote API has hardcoded fallback
if api_fails:
    return DEFAULT_QUOTE
```

### Graceful Degradation

- If all sources fail: Display "OFFLINE" message
- If logos missing: Skip animation, proceed with modes
- If single source fails: Continue cycle with other modes
- Never show blank screen or crash

---

## Testing Scenarios

### Priority 1 Interrupt Test (Envoyer Deploying)

1. Start auto mode
2. Let it cycle to Football or Quote
3. Trigger Envoyer deployment (manually or wait for real deploy)
4. Verify: Immediately interrupts current mode, switches to Envoyer
5. Verify: Stays on Envoyer until status returns to "Finished"
6. Verify: Resumes normal cycle after priority clears

### Priority 2 Interrupt Test (Train Delays)

1. Start auto mode
2. Let it cycle to Football or Quote
3. Trigger train delay (wait for real delay or cancelled train)
4. Verify: Immediately interrupts current mode, switches to Trains
5. Verify: Displays Trains for 60s (normal duration)
6. Verify: Resumes normal cycle after trains display completes
7. Verify: Does NOT interrupt again unless delay state changes (increases/decreases/new train delayed)
8. Change delay (e.g., 5 min → 10 min delay)
9. Verify: Interrupts current mode again to show updated status

### Priority Hierarchy Test (Both Active)

1. Start auto mode displaying Trains (delayed)
2. Trigger Envoyer deployment
3. Verify: Envoyer priority overrides, switches to Envoyer
4. Verify: Stays on Envoyer until status returns to "Finished" (CRITICAL behavior)
5. Wait for Envoyer to finish
6. Verify: Resumes normal cycle (train delay already shown once, won't re-interrupt unless state changed)

### Cycle Flow Test

1. Start auto mode
2. Observe full cycle: Envoyer → Football → Trains → Quote → repeat
3. Verify: Logo animation between each mode
4. Verify: Football skipped if no live matches
5. Verify: Each mode displays for completion-based duration (not fixed timeout)
6. Verify: Envoyer shows static + scrolling text until scroll completes
7. Verify: Football shows all matches (15s each)
8. Verify: Trains displays for 60s with live updates
9. Verify: Quote scrolls completely before transitioning

### Edge Cases

- No logos in folder (should skip animation)
- No live football matches (should skip Football mode)
- API failures (should use fallbacks)
- User quits during logo animation (should exit cleanly)
- User quits during mode display (should exit cleanly)
- Both priorities active simultaneously (Envoyer takes precedence)
- Priority clears during display (CRITICAL: completes when status changes; HIGH: completes current 60s display)
- Train delay state changes mid-cycle (should interrupt and show updated status)
- Same train delay persists (should NOT re-interrupt, already shown once)

---

## Summary

**Auto Mode** provides a hands-free display system that:

✅ Cycles through all data sources automatically  
✅ **CRITICAL Priority (Envoyer deploying)**: Interrupts immediately and loops until status returns to "Finished"  
✅ **HIGH Priority (Train delays)**: Interrupts immediately, shows once (60s), then resumes cycle. Re-interrupts only if delay state changes.  
✅ Shows company logos as transition animations  
✅ Polls data in background without blocking display  
✅ Skips Football when no live matches  
✅ Integrates cleanly with existing menu system  
✅ Handles errors gracefully with fallbacks  
✅ Supports easy expansion (new modes, config file, etc.)  

**Key Innovation**: Dual-priority interrupt system with different behaviors:
- **Priority 1 (CRITICAL)**: Loop and stay on mode until resolved
- **Priority 2 (HIGH)**: Show once and resume, re-interrupt only on state change
