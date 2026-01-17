# Auto Mode Implementation Checklist

This document breaks down the Auto Mode implementation into small, manageable steps. Complete each step, test it, and commit before moving to the next.

---

## Phase 1: Project Setup & Basic Structure

### Step 1.1: Create Quote Source Module
- [ ] Create `src/ipixel_display/quote_source.py`
- [ ] Add `fetch_quote()` async function with quotable.io API
- [ ] Add fallback quote for API failures
- [ ] Test: Run `python -c "import asyncio; from ipixel_display.quote_source import fetch_quote; print(asyncio.run(fetch_quote()))"` and verify quote returns
- [ ] **COMMIT**: `git add . && git commit -m "Add quote source module with quotable.io API integration"`

### Step 1.2: Create Logos Directory Structure
- [ ] Create `src/ipixel_display/data/` directory (if not exists)
- [ ] Create `src/ipixel_display/data/logos/` directory
- [ ] Add `.gitkeep` file to `data/logos/` to track the empty directory
- [ ] Add README note in `data/logos/README.md` explaining logo requirements (BMP, 64x20 recommended)
- [ ] **COMMIT**: `git add . && git commit -m "Add logos directory structure for auto mode transitions"`

### Step 1.3: Create Auto Mode Module Skeleton
- [ ] Create `src/ipixel_display/auto_mode.py`
- [ ] Add `AutoModeOrchestrator` class with `__init__` method
- [ ] Add basic imports (asyncio, pathlib, typing, Image from PIL)
- [ ] Add class docstring explaining purpose
- [ ] Add configuration constants at top of file:
  - `POLL_INTERVAL = 10`
  - `ENVOYER_STATIC_DURATION = 5`
  - `FOOTBALL_PER_MATCH_DURATION = 15`
  - `TRAINS_DISPLAY_DURATION = 60`
  - `SCROLL_SPEED = 50`
  - `SCROLL_CHAR_WIDTH_EST = 6`
  - `LOGO_SCROLL_SPEED = 2`
  - `LOGO_FRAME_DELAY = 0.05`
  - `AUTO_TRAIN_ROUTE_INDEX = 1`
  - `ENVOYER_PRIORITY_STATES = ["deploying", "building", "uploading", "pending"]`
- [ ] Test: Import the module `python -c "from ipixel_display.auto_mode import AutoModeOrchestrator"`
- [ ] **COMMIT**: `git add . && git commit -m "Add AutoModeOrchestrator skeleton with configuration constants"`

---

## Phase 2: Core Infrastructure - State & Polling

### Step 2.1: Initialize State Variables
- [ ] In `__init__`, add instance variables:
  - `self.client` (WebSocketDisplayClient)
  - `self.keyboard` (Keyboard)
  - `self.verbose` (bool)
  - `self.running = False`
  - `self.current_mode = None`
  - `self.logo_index = 0`
  - `self.logos = []`
  - `self.envoyer_data = None`
  - `self.football_data = None`
  - `self.trains_data = None`
  - `self.quote_data = None`
  - `self.last_train_delay_state = None`
- [ ] Test: Instantiate class with mock client/keyboard
- [ ] **COMMIT**: `git add . && git commit -m "Initialize AutoModeOrchestrator state variables"`

### Step 2.2: Implement Background Polling
- [ ] Add `async def background_polling(self)` method
- [ ] Import data fetching functions from existing apps:
  - `from .envoyer_app import EnvoyerApp`
  - `from .football_app import FootballApp`
  - `from .trains_app import get_train_departures, PREDEFINED_ROUTES`
  - `from .quote_source import fetch_quote`
- [ ] Implement polling loop with `asyncio.gather()` for parallel fetching
- [ ] Update cached data (`self.envoyer_data`, etc.) from results
- [ ] Add error handling per source (log failures, keep old data)
- [ ] Add verbose logging of poll results
- [ ] Sleep for `POLL_INTERVAL` between polls
- [ ] Test: Create test script that runs background_polling for 30s and prints results
- [ ] **COMMIT**: `git add . && git commit -m "Implement background polling with parallel data fetching"`

### Step 2.3: Implement Priority Check Methods
- [ ] Add `def is_envoyer_deploying(self) -> bool`
  - Check if `self.envoyer_data` status contains any `ENVOYER_PRIORITY_STATES`
  - Return `False` if no data
- [ ] Add `def has_train_delays(self) -> bool`
  - Check if any train has `is_cancelled == True` or `delay_minutes > 0`
  - Return `False` if no data
- [ ] Add `def get_train_delay_state(self) -> Optional[str]`
  - Build sorted hash string of delayed trains (e.g., "TWY:5min|RDG:CANCELLED")
  - Return `None` if no delays
- [ ] Test: Create unit tests for each method with mock data
- [ ] **COMMIT**: `git add . && git commit -m "Add priority check methods for interrupt detection"`

---

## Phase 3: Duration Calculation

### Step 3.1: Implement Scroll Duration Estimator
- [ ] Add `def estimate_scroll_duration(self, text: str) -> int`
- [ ] Calculate text width: `len(text) * SCROLL_CHAR_WIDTH_EST`
- [ ] Calculate total distance: `text_width + 64` (display width)
- [ ] Calculate duration: `(total_distance / SCROLL_SPEED) + 3` (safety margin)
- [ ] Return as integer seconds
- [ ] Test: Verify with various text lengths (short, medium, long)
- [ ] **COMMIT**: `git add . && git commit -m "Add scroll duration estimation for text animations"`

### Step 3.2: Implement Mode Duration Calculator
- [ ] Add `def get_mode_duration(self, mode: str) -> int`
- [ ] Handle `mode == "envoyer"`:
  - Static: 5s
  - Scrolling: `estimate_scroll_duration(full_text)`
  - Return sum
- [ ] Handle `mode == "football"`:
  - Return `15 * len(self.football_data)` (handled separately)
- [ ] Handle `mode == "trains"`:
  - Return `60` (fixed, live updating)
- [ ] Handle `mode == "quote"`:
  - Return `estimate_scroll_duration(quote_text)`
- [ ] Add fallback durations for missing data
- [ ] Test: Verify calculations with mock data for each mode
- [ ] **COMMIT**: `git add . && git commit -m "Add mode duration calculator for completion-based timing"`

---

## Phase 4: Logo Transitions

### Step 4.1: Implement Logo Loading
- [ ] Add `def load_logos(self)`
- [ ] Get logos directory path: `Path(__file__).parent / "data" / "logos"`
- [ ] Check if directory exists
- [ ] Find all `.bmp` files with `sorted(logos_dir.glob("*.bmp"))`
- [ ] Store in `self.logos` list
- [ ] Add verbose logging of found logos
- [ ] Handle gracefully if no logos found (empty list)
- [ ] Test: Create test BMPs and verify loading
- [ ] **COMMIT**: `git add . && git commit -m "Add logo loading from data/logos directory"`

### Step 4.2: Implement Logo Animation
- [ ] Add `async def animate_logo_transition(self)`
- [ ] Call `load_logos()` if `self.logos` is empty
- [ ] Skip animation if no logos (brief pause instead)
- [ ] Pick next logo using `self.logo_index` (rotate with modulo)
- [ ] Load logo image with `Image.open()`
- [ ] Create animation loop:
  - Start x=64, end x=-logo_width, step=-2
  - Create black background frame (64x20)
  - Paste logo at current x position
  - Save to temp BMP file
  - Send to display with `self.client.send_image()`
  - Clean up temp file
  - Check for user quit
  - Sleep `LOGO_FRAME_DELAY`
- [ ] Test: Run animation with test logo, verify smooth scrolling
- [ ] **COMMIT**: `git add . && git commit -m "Add logo transition animation with right-to-left scroll"`

---

## Phase 5: Mode Rendering - Envoyer

### Step 5.1: Implement Envoyer Text Builders
- [ ] Add `def build_envoyer_scroll_text(self, data: dict) -> str`
- [ ] Extract: release, commit, author, message, status
- [ ] Format: `"{release} / {commit}: {author}: {message}: {status}"`
- [ ] Add `def get_status_color(self, status: str) -> str`
- [ ] Map status to colors:
  - "deployed"/"finished"/"successful" → "00ff00" (green)
  - "failed"/"error"/"cancelled" → "ff0000" (red)
  - "deploying"/"building"/"uploading"/"pending" → "ffaa00" (amber)
  - Default → "ffffff" (white)
- [ ] Test: Verify text formatting and color mapping with mock data
- [ ] **COMMIT**: `git add . && git commit -m "Add Envoyer text builders and status color mapping"`

### Step 5.2: Implement Envoyer Display
- [ ] Add `async def display_envoyer(self)`
- [ ] Handle missing data case (send "Envoyer: N/A")
- [ ] Phase 1: Send static release version
  - Use `animation=0, speed=0`
  - Get color from `get_status_color()`
  - Sleep for `ENVOYER_STATIC_DURATION`
- [ ] Phase 2: Send scrolling full text
  - Build text with `build_envoyer_scroll_text()`
  - Calculate duration with `estimate_scroll_duration()`
  - Use `animation=1, speed=50`
  - Sleep for calculated duration
- [ ] Test: Run with mock Envoyer data, verify both phases display
- [ ] **COMMIT**: `git add . && git commit -m "Add Envoyer display with static and scrolling phases"`

### Step 5.3: Implement Envoyer Priority Display
- [ ] Add `async def display_envoyer_priority(self)`
- [ ] Loop while `self.is_envoyer_deploying()`:
  - Call `display_envoyer()`
  - Check for user quit
  - Re-poll Envoyer data if needed
  - Log verbose message about staying in priority mode
- [ ] Test: Mock deploying status, verify loops until finished
- [ ] **COMMIT**: `git add . && git commit -m "Add Envoyer priority display that loops until resolved"`

---

## Phase 6: Mode Rendering - Football

### Step 6.1: Implement Football Match Renderer
- [ ] Add `async def render_football_match(self, match: dict)`
- [ ] Import from football_app: `from .football_app import create_score_image, get_team_color_hex`
- [ ] Extract match data: home_team, away_team, home_score, away_score, minute
- [ ] Get team colors with `get_team_color_hex()`
- [ ] Create score image with `create_score_image()`
- [ ] Save to temp BMP file
- [ ] Send to display with `self.client.send_image()`
- [ ] Clean up temp file
- [ ] Test: Render mock match data, verify display
- [ ] **COMMIT**: `git add . && git commit -m "Add football match renderer using existing score image creation"`

### Step 6.2: Implement All Matches Display
- [ ] Add `async def display_all_football_matches(self)`
- [ ] Skip if `self.football_data` is empty
- [ ] Loop through each match with index
- [ ] Call `render_football_match(match)` for each
- [ ] Display for `FOOTBALL_PER_MATCH_DURATION` seconds (15s)
- [ ] During display loop:
  - Check for CRITICAL priority (Envoyer deploying) - return if true
  - Check for user quit
  - Sleep 1 second
- [ ] Add verbose logging of match progress
- [ ] Test: Mock multiple matches, verify all display for 15s each
- [ ] **COMMIT**: `git add . && git commit -m "Add display for all football matches with interrupt checks"`

---

## Phase 7: Mode Rendering - Trains

### Step 7.1: Implement Train Display
- [ ] Add `async def display_trains(self)`
- [ ] Get PAD-TWY route: `from_code, to_code, _ = PREDEFINED_ROUTES[AUTO_TRAIN_ROUTE_INDEX]`
- [ ] Use cached `self.trains_data` or fetch with `get_train_departures(from_code, to_code)`
- [ ] Handle no departures case (send "No trains" in red)
- [ ] Import from trains_app: `from .trains_app import create_train_display_image`
- [ ] Create train display image with scroll_offset=0
- [ ] Save to temp BMP
- [ ] Send to display
- [ ] Clean up temp file
- [ ] Test: Mock train data, verify display
- [ ] **COMMIT**: `git add . && git commit -m "Add trains display using existing train image creation"`

### Step 7.2: Implement Trains Priority Display
- [ ] Add `async def display_trains_priority(self)`
- [ ] Call `display_trains()` once
- [ ] Display for `TRAINS_DISPLAY_DURATION` (60s)
- [ ] During display loop:
  - Check for CRITICAL priority (Envoyer deploying) - break if true
  - Check for user quit
  - Sleep 1 second
- [ ] Add verbose logging
- [ ] Test: Verify displays for 60s then exits
- [ ] **COMMIT**: `git add . && git commit -m "Add trains priority display with 60s duration"`

---

## Phase 8: Mode Rendering - Quote

### Step 8.1: Implement Quote Display
- [ ] Add `def format_quote(self, quote: dict) -> str`
- [ ] Format: `'"{quote["content"]}" - {quote["author"]}'`
- [ ] Add `async def display_quote(self)`
- [ ] Use cached `self.quote_data` or fetch with `fetch_quote()`
- [ ] Format quote text
- [ ] Calculate duration with `estimate_scroll_duration()`
- [ ] Send scrolling text:
  - Use `animation=1, speed=50`
  - Color: "00ffff" (cyan)
  - Font: "CUSONG"
- [ ] Sleep for calculated duration
- [ ] Test: Mock quote data, verify scrolling display
- [ ] **COMMIT**: `git add . && git commit -m "Add quote display with scrolling text"`

---

## Phase 9: Main Display Loop

### Step 9.1: Implement Mode Renderer Dispatcher
- [ ] Add `async def render_mode(self, mode: str)`
- [ ] Dispatch to appropriate display method:
  - "envoyer" → `display_envoyer()`
  - "football" → `display_all_football_matches()`
  - "trains" → `display_trains()`
  - "quote" → `display_quote()`
- [ ] Add verbose logging of mode switch
- [ ] Test: Call with each mode name, verify correct method called
- [ ] **COMMIT**: `git add . && git commit -m "Add mode renderer dispatcher"`

### Step 9.2: Implement Display Mode With Interrupt
- [ ] Add `async def display_mode_with_interrupt(self, mode: str) -> bool`
- [ ] Get duration with `get_mode_duration(mode)`
- [ ] Log duration (verbose)
- [ ] Call `render_mode(mode)`
- [ ] For football, call `display_all_football_matches()` and return early
- [ ] Display loop for calculated duration:
  - Check for CRITICAL priority (Envoyer deploying) - return True if detected
  - Check for user quit - set `self.running = False`, return True
  - For trains mode, update display every second (if needed)
  - Sleep 1 second
- [ ] Return False if completed normally (not interrupted)
- [ ] Test: Mock each mode, verify interrupt detection
- [ ] **COMMIT**: `git add . && git commit -m "Add display mode with interrupt checking"`

### Step 9.3: Implement Main Run Loop
- [ ] Add `async def run(self, keyboard)`
- [ ] Store keyboard: `self.keyboard = keyboard`
- [ ] Set `self.running = True`
- [ ] Initialize `last_train_delay_state = None`
- [ ] Start background polling task: `poll_task = asyncio.create_task(self.background_polling())`
- [ ] Main while loop (`while self.running`):
  - **Priority 1 Check**: If Envoyer deploying, call `display_envoyer_priority()`, animate logo, continue
  - **Priority 2 Check**: Get current train delay state, compare to last state, if changed call `display_trains_priority()`, animate logo, update last state, continue
  - Clear delay state if no longer delayed
  - **Normal cycle**: Loop through ["envoyer", "football", "trains", "quote"]
    - Skip football if no data
    - Call `display_mode_with_interrupt(mode)`
    - If interrupted, break out of cycle
    - Animate logo after successful display
    - Check for user quit
- [ ] Finally: Cancel poll_task
- [ ] Test: Run full loop with mock data, verify cycle and interrupts
- [ ] **COMMIT**: `git add . && git commit -m "Add main run loop with dual-priority interrupt logic"`

---

## Phase 10: Menu Integration

### Step 10.1: Add Auto Mode Menu Item
- [ ] Open `src/ipixel_display/menu.py`
- [ ] In `MenuSystem.__init__`, after games_menu definition, add:
  - `auto_menu = MenuItem("auto", "<AUTO>", "ff00ff")`
- [ ] Add to items list: `self.items: List[MenuItem] = [data_menu, games_menu, auto_menu]`
- [ ] Test: Run menu system, verify 3 top-level items appear
- [ ] **COMMIT**: `git add . && git commit -m "Add AUTO menu item to top-level menu"`

### Step 10.2: Wire Up Auto Mode Launch
- [ ] In `menu.py`, find `launch_app()` method
- [ ] Add case for auto mode:
  ```python
  elif current_item.name == "auto":
      from .auto_mode import AutoModeOrchestrator
      orchestrator = AutoModeOrchestrator(self.client, verbose=self.verbose)
      await orchestrator.run(keyboard)
      await self.display_current()
  ```
- [ ] Test: Navigate to AUTO menu item, press select, verify auto mode starts
- [ ] Test: Press 'q' to quit, verify returns to menu
- [ ] **COMMIT**: `git add . && git commit -m "Wire up auto mode launch from menu system"`

---

## Phase 11: Integration Testing

### Step 11.1: Test Normal Cycle Flow
- [ ] Start auto mode from menu
- [ ] Observe full cycle: Envoyer → Logo → Football → Logo → Trains → Logo → Quote → Logo → repeat
- [ ] Verify each mode displays for completion-based duration
- [ ] Verify logo animations between modes
- [ ] Verify football skipped if no live matches
- [ ] Document any issues found
- [ ] Fix issues and re-test
- [ ] **COMMIT**: `git add . && git commit -m "Fix: [describe any issues fixed during normal cycle testing]"`

### Step 11.2: Test Priority 1 (Envoyer Deploying)
- [ ] Start auto mode
- [ ] Trigger Envoyer deployment (or mock deploying status)
- [ ] Verify immediately interrupts current mode
- [ ] Verify displays Envoyer with deploying status (amber color)
- [ ] Verify loops and stays on Envoyer
- [ ] Change status to "Finished"
- [ ] Verify resumes normal cycle
- [ ] Document any issues
- [ ] Fix and re-test
- [ ] **COMMIT**: `git add . && git commit -m "Fix: [describe any Priority 1 issues fixed]"`

### Step 11.3: Test Priority 2 (Train Delays)
- [ ] Start auto mode
- [ ] Wait for or trigger train delay
- [ ] Verify immediately interrupts current mode
- [ ] Verify displays Trains with delay information
- [ ] Verify displays for 60s then resumes cycle
- [ ] Verify does NOT interrupt again with same delay
- [ ] Change delay (increase delay_minutes or add new delayed train)
- [ ] Verify interrupts again with updated status
- [ ] Document any issues
- [ ] Fix and re-test
- [ ] **COMMIT**: `git add . && git commit -m "Fix: [describe any Priority 2 issues fixed]"`

### Step 11.4: Test Priority Hierarchy
- [ ] Start auto mode displaying Trains (delayed)
- [ ] Trigger Envoyer deployment
- [ ] Verify Envoyer overrides and displays
- [ ] Verify stays on Envoyer until finished
- [ ] Verify resumes normal cycle (doesn't re-show trains)
- [ ] Document any issues
- [ ] Fix and re-test
- [ ] **COMMIT**: `git add . && git commit -m "Fix: [describe any priority hierarchy issues fixed]"`

### Step 11.5: Test Error Handling
- [ ] Test with no logos in directory (verify skips animation gracefully)
- [ ] Test with API failures (verify fallback quote works)
- [ ] Test with no football data (verify skips football mode)
- [ ] Test with no train data (verify shows "No trains")
- [ ] Test with all data sources failing (verify doesn't crash)
- [ ] Test user quit during logo animation (verify exits cleanly)
- [ ] Test user quit during mode display (verify exits cleanly)
- [ ] Document any issues
- [ ] Fix and re-test
- [ ] **COMMIT**: `git add . && git commit -m "Fix: [describe any error handling issues fixed]"`

---

## Phase 12: Polish & Documentation

### Step 12.1: Add Verbose Logging
- [ ] Review all methods for appropriate verbose logging
- [ ] Add logs for:
  - Mode transitions
  - Priority interrupts detected
  - Background poll results
  - Logo transitions
  - Duration calculations
- [ ] Test with `--verbose` flag, verify useful output
- [ ] **COMMIT**: `git add . && git commit -m "Add comprehensive verbose logging for debugging"`

### Step 12.2: Add Logo Directory README
- [ ] Create `src/ipixel_display/data/logos/README.md`
- [ ] Document logo specifications:
  - Format: BMP
  - Recommended size: 64x20 pixels
  - Naming: Any `.bmp` file
  - Behavior: Rotates through all logos found
- [ ] Add example of how to create/add logos
- [ ] **COMMIT**: `git add . && git commit -m "Add logos directory README with specifications"`

### Step 12.3: Update Main README
- [ ] Add Auto Mode section to `README.md`
- [ ] Document:
  - What auto mode does
  - How to access (<AUTO> menu item)
  - Priority system explanation
  - Logo requirements
  - How to quit (press 'q')
- [ ] **COMMIT**: `git add . && git commit -m "Update README with auto mode documentation"`

### Step 12.4: Code Review & Cleanup
- [ ] Review all code for:
  - Consistent formatting
  - Proper error handling
  - Type hints
  - Docstrings
  - Remove debug print statements
  - Remove commented-out code
- [ ] Run linter/formatter if available
- [ ] **COMMIT**: `git add . && git commit -m "Code cleanup and formatting"`

---

## Phase 13: Final Verification

### Step 13.1: Full End-to-End Test
- [ ] Fresh start: `ipixel-display --scan`
- [ ] Navigate to <AUTO> menu item
- [ ] Run auto mode for 30+ minutes
- [ ] Observe multiple full cycles
- [ ] Trigger both priority interrupts at least once
- [ ] Verify stable operation with no crashes
- [ ] Verify memory doesn't grow (no leaks)
- [ ] Document final observations
- [ ] **COMMIT**: `git add . && git commit -m "Final verification: auto mode stable for extended operation"`

### Step 13.2: Create Release Notes
- [ ] Create `CHANGELOG.md` entry for auto mode feature
- [ ] List all new features:
  - Auto mode cycling
  - Dual-priority interrupt system
  - Logo transitions
  - Quote of the day integration
  - Completion-based display durations
- [ ] Note any breaking changes (none expected)
- [ ] **COMMIT**: `git add . && git commit -m "Add auto mode to CHANGELOG"`

---

## Completion Checklist

- [ ] All phases completed (1-13)
- [ ] All commits made with descriptive messages
- [ ] Code tested and verified working
- [ ] Documentation updated
- [ ] No known bugs or issues
- [ ] Ready for production use

---

## Notes

- **Commit after each step**: This allows easy rollback if something breaks
- **Test before committing**: Don't commit broken code
- **Verbose flag is your friend**: Use it during development to see what's happening
- **Mock data for testing**: Create mock data files/functions to test without real APIs
- **One step at a time**: Don't rush ahead, complete each step fully

---

## Troubleshooting

If something goes wrong:

1. **Check the last commit**: `git log -1` - what was the last working state?
2. **Review verbose logs**: Run with `--verbose` to see detailed output
3. **Isolate the issue**: Test individual methods in isolation
4. **Check dependencies**: Ensure all imports are available
5. **Verify data sources**: Are APIs returning expected data?
6. **Ask for help**: If stuck, refer back to AUTO_MODE_PLAN.md for design details
