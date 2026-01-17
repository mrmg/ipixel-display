# iPIXEL Display

WebSocket-based menu system for iPIXEL LED displays using pypixelcolor.

## Features

- **Bluetooth Device Scanning** - Auto-discover nearby devices
- **WebSocket Connection** - Direct connection via pypixelcolor
- **Menu Navigation** - Left/right arrow keys to cycle options
- **Four Display Modes** - Football, Envoyer, Snake, Trains
- **Flexible Commands** - Text, images, brightness, and more
- **Color Support** - Full RGB color control for text
- **Animations** - Multiple text animation modes

## Installation

### Using pipx (Recommended - installs globally)

```bash
cd ipixel-display
pipx install --editable .
```

### Using venv (Local development)

```bash
cd ipixel-display
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -e .
```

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
