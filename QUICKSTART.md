# iPIXEL Display - Quick Start

## Installation

```bash
cd ipixel-display
pipx install --editable .
```

## Usage Examples

### 1. Scan and connect (easiest)

```bash
ipixel-display --scan
```

Output:
```
Scanning for devices (timeout=5.0s)...

Found 2 potential devices:
1. iPixel-LED (BAA8146C-60CD-D883-1D72-46FA34E210AE) [RSSI: -45]
2. Yeezer-Sign (1A:2B:3C:4D:5E:6F) [RSSI: -67]

Select device (number): 1

iPIXEL Display Menu
===================
Use LEFT/RIGHT arrow keys to navigate
Press 'q' to quit

< football >
```

### 2. Direct connection (if you know the address)

```bash
ipixel-display --device-address BAA8146C-60CD-D883-1D72-46FA34E210AE
```

### 3. With options

```bash
ipixel-display --scan --brightness 80 --verbose
```

## Navigation

Once running:

- **LEFT Arrow** → Previous menu item (trains → snake → envoyer → football)
- **RIGHT Arrow** → Next menu item (football → envoyer → snake → trains)
- **Q** → Quit

## Menu Items

1. **< football >** - Football data display mode
2. **< envoyer >** - Envoyer monitor mode
3. **< snake >** - Snake game mode
4. **< trains >** - Train times mode

The `< >` brackets indicate you can navigate left/right.

## Troubleshooting

### No devices found

```bash
ipixel-display --scan --scan-timeout 10.0
```

Increase scan timeout to 10 seconds.

### Connection issues

```bash
ipixel-display --scan -v
```

Enable verbose mode to see detailed connection logs.

### Permission errors (Linux)

You may need Bluetooth permissions:

```bash
sudo setcap cap_net_raw+ep $(which python3)
```

Or run with sudo (not recommended):

```bash
sudo ipixel-display --scan
```
