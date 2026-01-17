# Changelog

All notable changes to ipixel-display will be documented in this file.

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
