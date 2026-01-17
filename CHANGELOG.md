# Changelog

All notable changes to ipixel-display will be documented in this file.

## [0.2.0] - 2026-01-17

### Added - Auto Mode Feature
- **Auto Mode**: Intelligent automatic cycling through data sources with priority-based interrupts
  - Cycles through: Envoyer → Football → Trains → Quote of the Day → repeat
  - Logo transitions between modes (animated right-to-left scroll)
  - Completion-based display timing (each mode shows for exactly as long as needed)
  
- **Dual-Priority Interrupt System**:
  - **Priority 1 (CRITICAL)**: Envoyer deployment status (deploying, building, uploading, pending)
    - Immediately interrupts current mode
    - Loops continuously until deployment completes
  - **Priority 2**: Train delays/cancellations
    - Interrupts when delay state changes
    - Displays for 60 seconds
    - Won't re-interrupt for same delay state
  
- **Background Polling**: Parallel data fetching every 10 seconds
  - Envoyer deployment status
  - Live Premier League matches
  - Train departures (configurable route)
  - Quote of the day (quotable.io API)
  
- **Quote Integration**: New quote source module with quotable.io API
  - Fallback quote for API failures
  - Scrolling display with cyan color
  
- **Logo System**: Customizable BMP logo transitions
  - Directory: `src/ipixel_display/data/logos/`
  - Recommended size: 64x20 pixels
  - Automatic loading and rotation
  
- **Menu Integration**: New `<AUTO>` top-level menu item (purple)
  - Easy access from main menu
  - Press 'q' to quit and return

### Technical Improvements
- Async/await architecture for all data fetching
- Error handling with graceful fallbacks
- Verbose logging mode for debugging
- Configurable durations and speeds via constants

### Dependencies
- Added aiohttp >= 3.9.0 (for quote API)
- Added Pillow >= 10.0.0 (for image manipulation)

## [0.1.0] - 2026-01-08

### Added
- Initial release
- Bluetooth device scanning with auto-discovery
- WebSocket connection via pypixelcolor DeviceSession
- Menu system with 4 options (football, envoyer, snake, trains)
- Keyboard navigation with left/right arrow keys
- Text display with color and animation support
- Brightness control
- Verbose logging mode
- Example scripts demonstrating API usage

### Fixed
- Corrected pypixelcolor API usage - `execute_command` expects command functions, not strings
- Updated `send_text()`, `send_image()`, and `set_brightness()` to pass actual function objects

### Technical Details

**Correct API Usage:**
```python
from pypixelcolor.commands import send_text

async with WebSocketDisplayClient(address) as client:
    result = await client.session.execute_command(
        send_text.send_text,  # Pass the function object
        text="Hello",
        animation=1,
        speed=100
    )
```

**Incorrect (old) usage:**
```python
# This doesn't work - execute_command doesn't accept strings
result = await client.session.execute_command("send_text", *params)
```

### Dependencies
- pypixelcolor >= 0.4.0
- websockets >= 12.0
- bleak >= 0.21.0
