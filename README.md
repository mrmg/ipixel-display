# iPIXEL Display

WebSocket-based menu system for iPIXEL LED displays using pypixelcolor.

## Features

- **Bluetooth Device Scanning** - Auto-discover nearby devices
- **WebSocket Connection** - Direct connection via pypixelcolor
- **Menu Navigation** - Left/right arrow keys to cycle options
- **Auto Mode** - Intelligent automatic cycling through data sources
- **Data Display Modes** - Football scores, Envoyer deployments, Train schedules, Inspirational quotes
- **Games** - Snake, Conway's Game of Life, Runner
- **Flexible Commands** - Text, images, brightness, and more
- **Color Support** - Full RGB color control for text
- **Animations** - Multiple text animation modes

## Installation

### Using pipx (Recommended - installs globally)

```bash
cd ipixel-display
pipx install --editable .

# Install required CLI tools for auto mode
pipx inject ipixel-display ../envoyer_monitor
pipx inject ipixel-display ../train_times
pipx inject ipixel-display ../football_data
```

**Note**: Auto mode requires three companion CLI tools:
- `envoyer-monitor` - Deployment status monitoring
- `train-times` - UK train departure information
- `football-data` - Premier League match data

These are injected into the same pipx environment to ensure all dependencies are available.

### Using venv (Local development)

```bash
cd ipixel-display
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -e .

# Install required CLI tools for auto mode
pip install -e ../envoyer_monitor -e ../train_times -e ../football_data
```

**Note**: Auto mode requires three companion CLI tools:
- `envoyer-monitor` - Deployment status monitoring
- `train-times` - UK train departure information
- `football-data` - Premier League match data

These are separate projects that must be installed alongside ipixel-display.

## Usage

### Scan for devices (recommended)

```bash
ipixel-display --scan
```

This will automatically scan for nearby iPIXEL/Yeezer devices and let you select one.

### Use specific device address

```bash
ipixel-display --device-address BAA8146C-60CD-D883-1D72-46FA34E210AE
```

### Additional options

```bash
# With brightness control
ipixel-display --scan --brightness 80

# With verbose output
ipixel-display --scan -v
```

**Font:** Uses VCR_OSD_MONO (retro monospace font) for optimal readability on LED displays.

Navigate with arrow keys (left/right) to cycle through menu options.

## Auto Mode

Auto Mode provides an intelligent, hands-free display experience that cycles through different data sources with priority-based interrupts.

### What It Does

Auto Mode automatically rotates through:
1. **Envoyer** - Deployment status from envoyer-monitor
2. **Football** - Live Premier League match scores (when available)
3. **Trains** - Departure board for your configured route
4. **Quote** - Inspirational quote of the day

Between each mode, animated logo transitions scroll across the display (if logos are configured).

### Priority System

Auto Mode features a two-tier interrupt system:

**Priority 1 (CRITICAL): Envoyer Deployment**
- When a deployment is detected (building, deploying, uploading, pending), Auto Mode immediately interrupts
- Continuously displays deployment status until completion
- Resumes normal cycle after deployment finishes

**Priority 2: Train Delays**
- When train delays or cancellations are detected, Auto Mode interrupts
- Displays delayed train information for 60 seconds
- Only interrupts once per unique delay state (won't interrupt repeatedly for the same delays)

### How to Access

1. Start ipixel-display: `ipixel-display --scan`
2. Navigate to `<AUTO>` menu item (purple)
3. Press Enter to start
4. Press 'q' to quit and return to menu

### Customization

**Logo Transitions**
- Place BMP files (64x20 pixels recommended) in `src/ipixel_display/data/logos/`
- Logos automatically load and rotate between modes
- See `src/ipixel_display/data/logos/README.md` for specifications

**Train Route**
- Default route: PAD-TWY (Paddington to Twyford)
- Change route by editing `AUTO_TRAIN_ROUTE_INDEX` in `auto_mode.py`

**Timing Configuration**
- All durations and speeds can be adjusted via constants in `auto_mode.py`
- Polling interval, display durations, scroll speeds, etc.

### Technical Details

- **Completion-based timing**: Each mode displays for exactly as long as needed (e.g., scrolling text calculates duration based on text length)
- **Background polling**: Data sources polled every 10 seconds in parallel
- **Error handling**: Gracefully handles API failures with fallbacks
- **Verbose mode**: Run with `-v` flag for detailed logging of mode transitions and interrupts
