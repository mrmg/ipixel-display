"""
Command-line interface for ipixel-output.
"""

import sys
import json
import argparse
import asyncio
import re
import os
from datetime import datetime, timedelta
from typing import List, Union, Optional

from .display import display_loop, DisplayState, send_image, WRITE_CHAR, make_brightness_command, make_power_command

from .discovery import find_devices, select_device
from .snake import SnakeGame, Direction
from .input_handler import AsyncKeyboardInput
from .snake_pixel_renderer import render_snake_game_pixels
from .websocket_display import snake_game_websocket_loop
from .apps.drivers_app import DriversApp


def read_stdin() -> str:
    """Read all input from stdin if available."""
    if not sys.stdin.isatty():
        return sys.stdin.read().strip()
    return ""


def parse_time_to_seconds_until(etd: str) -> Optional[int]:
    """
    Parse an ETD time string (HH:MM or "On time") and return seconds until that time.
    Returns None if the time cannot be parsed or is "On time".
    """
    if not etd or etd.lower() == "on time" or etd.lower() == "cancelled":
        return None
    
    try:
        # Parse HH:MM format
        time_parts = etd.split(":")
        if len(time_parts) != 2:
            return None
        
        hours = int(time_parts[0])
        minutes = int(time_parts[1])
        
        now = datetime.now()
        target_time = now.replace(hour=hours, minute=minutes, second=0, microsecond=0)
        
        # If the target time is in the past today, assume it's tomorrow
        if target_time < now:
            target_time += timedelta(days=1)
        
        # Calculate seconds until target time
        delta = target_time - now
        return int(delta.total_seconds())
        
    except (ValueError, IndexError):
        return None


def extract_refresh_interval_from_output(output: str, mode: str = "auto") -> Optional[int]:
    """
    Extract the refresh interval from command output based on the mode.
    
    Args:
        output: The command output to parse
        mode: Parsing mode - "auto", "json", or "text"
    
    Returns:
        Seconds until the next departure, or None if parsing fails
    """
    if not output.strip():
        return None
    
    # Try JSON first if it looks like JSON
    if mode in ("auto", "json") and output.strip().startswith('{'):
        try:
            data = json.loads(output)
            
            # Handle train-times JSON format
            if isinstance(data, list) and len(data) > 0:
                first_item = data[0]
                if isinstance(first_item, dict):
                    # Check if this is train data (has 'etd' field)
                    if "etd" in first_item:
                        etd = first_item.get("etd", "")
                        return parse_time_to_seconds_until(etd)
                    # Check if this is football data (has 'time' field)
                    elif "time" in first_item:
                        match_time = first_item.get("time", "")
                        return parse_time_to_seconds_until(match_time)

            # Handle wrapped format
            if isinstance(data, dict):
                departures = data.get("departures", data.get("rows", []))
                if isinstance(departures, list) and len(departures) > 0:
                    first = departures[0]
                    if isinstance(first, dict):
                        etd = first.get("etd", "")
                        return parse_time_to_seconds_until(etd)
                        
        except json.JSONDecodeError:
            pass
    
    # Try text mode parsing for led-legacy formats
    if mode in ("auto", "text"):
        all_lines = output.strip().split('\n')
        
        # Pattern to find departure times in [white] tags
        time_pattern = r'\[white\](\d{2}:\d{2})\[/\]'
        
        # Collect all potential departure times from all lines
        # Each entry is (seconds_until_scheduled, actual_departure_with_delay)
        candidates = []
        now = datetime.now()
        
        for line in all_lines:
            # Look for the main departure time in [white] tags
            time_match = re.search(time_pattern, line)
            if time_match:
                time_str = time_match.group(1)
                
                # Parse time to check if it's today or tomorrow
                try:
                    time_parts = time_str.split(":")
                    hours = int(time_parts[0])
                    minutes = int(time_parts[1])
                    
                    target_time = now.replace(hour=hours, minute=minutes, second=0, microsecond=0)
                    
                    # If target time is in the past today, skip it (train already departed)
                    if target_time < now:
                        continue
                    
                    # Calculate seconds until scheduled departure
                    seconds_until = int((target_time - now).total_seconds())
                    
                    # Check for delay indicator on this line - format: [right][color]DD[/][/right]
                    delay_match = re.search(r'\[right\]\[(\w+)\](\d{1,3})\[/\]', line)
                    delay_minutes = 0
                    if delay_match:
                        delay_str = delay_match.group(2)
                        delay_minutes = int(delay_str)
                    
                    actual_departure = seconds_until + (delay_minutes * 60)
                    candidates.append(actual_departure)
                    
                except (ValueError, IndexError):
                    continue
        
        # Find the earliest future departure
        if candidates:
            return min(candidates)
        
        # If no future departure found (all trains departed), return None
        # This will trigger immediate refresh to fetch new schedule
        return None
    
    return None


def parse_input_string(input_str: str) -> List[dict]:
    """Parse input string (JSON or lines) into row config list."""
    if not input_str:
        return []
        
    rows_data = []
    
    # Try parsing as JSON first if it looks like JSON
    if input_str.strip().startswith('{') and input_str.strip().endswith('}'):
        try:
            data = json.loads(input_str)
            rows_data = data.get('rows', [])
            
            # Handle simple list of strings in JSON
            if isinstance(rows_data, list) and all(isinstance(x, str) for x in rows_data):
                rows_data = [{"text": x} for x in rows_data]
            
            # Note: We can't extract brightness/address here easily as this is just for rows
            # This logic assumes the caller handles top-level config if getting full JSON
            return rows_data
            
        except json.JSONDecodeError:
            pass # Fallback to text lines
    
    # Text mode
    lines = input_str.split('\n')
    lines = [line.strip() for line in lines if line.strip()]
    rows_data = [{"text": line} for line in lines]
    
    return rows_data


async def animate_train_departure(state: DisplayState, new_rows: List[dict], new_output: str, old_output: str):
    parsed_old = parse_input_string(old_output)
    parsed_new = parse_input_string(new_output)
    
    if len(parsed_old) < 2 or len(parsed_new) < 2:
        await state.update(new_rows)
        await asyncio.sleep(1.0)
        return
    
    train1_old = parsed_old[0] if len(parsed_old) > 0 else {"text": ""}
    stations1_old = parsed_old[1] if len(parsed_old) > 1 else {"text": ""}
    
    train1_new = parsed_new[0] if len(parsed_new) > 0 else {"text": ""}
    stations1_new = parsed_new[1] if len(parsed_new) > 1 else {"text": ""}
    train2_new = parsed_new[2] if len(parsed_new) > 2 else {"text": ""}
    
    frames = 14
    
    for frame in range(frames + 1):
        offset = -frame
        
        five_line_data = [
            {**train1_old, "y_offset": offset},
            {**stations1_old, "y_offset": offset},
            {**train1_new, "y_offset": offset},
            {**stations1_new, "y_offset": offset},
            {**train2_new, "y_offset": offset}
        ]
        
        await state.update(five_line_data)
        await asyncio.sleep(0.1)
    
    await state.update(new_rows)
    await asyncio.sleep(0.5)


async def snake_game_loop(keyboard: AsyncKeyboardInput, client, brightness: int = 80, verbose: bool = False):
    """Run the snake game with real-time pixel rendering and delta pixel updates."""
    game = SnakeGame(width=64, height=20, grid_size=2)
    
    if verbose:
        print("Snake game started. Use arrow keys to move, 'q' to quit.", file=sys.stderr)
    
    if client:
        try:
            await client.write_gatt_char(WRITE_CHAR, make_power_command(True), response=False)
            await asyncio.sleep(0.5)
            await client.write_gatt_char(WRITE_CHAR, make_brightness_command(brightness), response=False)
            await asyncio.sleep(0.5)
        except Exception as e:
            if verbose:
                print(f"Warning: Could not initialize device: {e}", file=sys.stderr)
    
    import time
    
    frame_counter = 0
    last_device_update = 0
    device_update_interval = 0.0667
    last_state = None
    
    while not game.game_over:
        key = keyboard.get_key()
        if key == 'UP':
            game.set_direction(Direction.UP)
        elif key == 'DOWN':
            game.set_direction(Direction.DOWN)
        elif key == 'LEFT':
            game.set_direction(Direction.LEFT)
        elif key == 'RIGHT':
            game.set_direction(Direction.RIGHT)
        elif key == 'QUIT':
            break
        
        game.update()
        frame_counter += 1
        
        game_state = game.get_state()
        state_hash = (tuple(game_state['snake']), game_state['food'], game_state['game_over'])
        state_changed = last_state != state_hash
        last_state = state_hash
        
        now = time.time()
        should_send_to_device = client and state_changed and (now - last_device_update) >= device_update_interval
        should_render_terminal = not client
        
        if should_send_to_device or should_render_terminal:
            img = render_snake_game_pixels(game_state)
            
            if should_send_to_device:
                try:
                    await send_image(client, img)
                    last_device_update = now
                    if verbose:
                        print(f"Frame {frame_counter}: Sent full image", file=sys.stderr)
                except Exception as e:
                    if verbose:
                        print(f"Error sending image: {e}", file=sys.stderr)
            
            if should_render_terminal:
                print("\033[H\033[J", end="")
                print("┌" + "─" * 64 + "┐")
                for y in range(20):
                    row = "│"
                    for x in range(64):
                        pixel = img.getpixel((x, y))
                        if isinstance(pixel, tuple):
                            r, g, b = pixel[0], pixel[1], pixel[2]
                        else:
                            r, g, b = pixel, pixel, pixel
                        
                        if r == 0 and g == 0 and b == 0:
                            row += " "
                        else:
                            row += f"\033[38;2;{r};{g};{b}m█\033[0m"
                    row += "│"
                    print(row)
                print("└" + "─" * 64 + "┘")
                print(f"Score: {game.score}")
        
        await asyncio.sleep(0.0667)
    
    if verbose:
        print(f"Game Over! Final Score: {game.score}", file=sys.stderr)


async def drivers_app_loop(app: DriversApp, state: DisplayState, keyboard: AsyncKeyboardInput):
    """Run the drivers app loop."""
    while True:
        key = keyboard.get_key()
        if key:
            if not await app.handle_input(key):
                break
        
        lines = await app.fetch_data()
        await state.update(lines)
        await asyncio.sleep(0.1)


async def command_runner(state: DisplayState, command: str, interval: int, refresh_mode: str = "fixed", verbose: bool = False):
    """Run command periodically and update display state.
    
    Args:
        state: DisplayState to update
        command: Command to execute
        interval: Default/fallback interval in seconds
        refresh_mode: "fixed" for constant interval, "auto" for dynamic based on departure time
    """
    last_output = None
    last_first_train_time = None
    waiting_for_new_train = False
    wait_start_time = None
    first_run = True
    
    await asyncio.sleep(2)
    if verbose:
        print("Command runner ready, fetching initial data...", file=sys.stderr)
    
    while True:
        try:
            # Ensure PATH includes user local bin
            env = os.environ.copy()
            env['PATH'] = env.get('PATH', '') + ':/home/mrmg/.local/bin'

            proc = await asyncio.create_subprocess_shell(
                command,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                env=env
            )
            stdout, stderr = await proc.communicate()

            print(f"Debug: proc.returncode = {proc.returncode}", file=sys.stderr)
            if proc.returncode == 0:
                print("Debug: Command succeeded", file=sys.stderr)
                output = stdout.decode().strip()
                if verbose:
                    print(f"Command output: {repr(output)}", file=sys.stderr)
                if output:
                    try:
                        rows = parse_input_string(output)
                        print(f"Debug: rows = {rows}, bool(rows) = {bool(rows)}", file=sys.stderr)
                    except Exception as e:
                        print(f"Debug: parse_input_string failed: {e}", file=sys.stderr)
                        rows = None
                    if verbose:
                        print(f"Parsed rows: {rows}", file=sys.stderr)
                    if rows:
                        data_changed = (output != last_output)
                        print(f"Debug: output={repr(output[:50])}, last_output={repr(last_output)}, data_changed={data_changed}", file=sys.stderr)

                        if verbose:
                            print(f"✓ Data changed, updating display with {len(rows)} rows", file=sys.stderr)
                        await state.update(rows)
                        last_output = output
                        if verbose:
                            print(f"✓ Screen updated", file=sys.stderr)

                        if refresh_mode == "auto":
                            dynamic_interval = extract_refresh_interval_from_output(output, "auto")

                            all_lines = output.strip().split('\n')
                            time_pattern = r'\[white\](\d{2}:\d{2})\[/\]'

                            all_train_times = []
                            for line in all_lines:
                                time_match = re.search(time_pattern, line)
                                if time_match:
                                    all_train_times.append(time_match.group(1))

                            current_first_train_time = all_train_times[0] if all_train_times else None
                            first_from_data = all_train_times[0] if len(all_train_times) > 0 else "N/A"
                            second_from_data = all_train_times[1] if len(all_train_times) > 1 else "N/A"
                            current_system_time = datetime.now().strftime("%H:%M:%S")

                            if current_first_train_time is None:
                                first_train_has_departed = False
                                seconds_until_first = None
                            else:
                                now = datetime.now()
                                try:
                                    time_parts = current_first_train_time.split(":")
                                    hours = int(time_parts[0])
                                    minutes = int(time_parts[1])
                                    first_train_time_dt = now.replace(hour=hours, minute=minutes, second=0, microsecond=0)
                                    departure_check_time = first_train_time_dt + timedelta(seconds=30)
                                    first_train_has_departed = (now >= departure_check_time)
                                    seconds_until_first = int((first_train_time_dt - now).total_seconds())
                                except:
                                    first_train_has_departed = False
                                    seconds_until_first = None

                            if verbose:
                                print(f"[{current_system_time}] Data: 1st={first_from_data}, 2nd={second_from_data} | Next in {seconds_until_first}s | 1st departed: {first_train_has_departed}", file=sys.stderr)

                            MIN_POLL_INTERVAL = 60
                            MAX_POLL_INTERVAL = 300

                            last_first_train_time = current_first_train_time

                            if first_train_has_departed:
                                if verbose:
                                    print(f"✓ First train departed, polling frequently", file=sys.stderr)
                                await asyncio.sleep(MIN_POLL_INTERVAL)
                            else:
                                wait_time = max(MIN_POLL_INTERVAL, min(seconds_until_first or MAX_POLL_INTERVAL, MAX_POLL_INTERVAL))
                                if verbose:
                                    print(f"Polling in {wait_time}s (until {current_first_train_time} scheduled departure)", file=sys.stderr)
                                await asyncio.sleep(wait_time)
                                continue
                            
                            first_train_changed = (current_first_train_time != last_first_train_time)
                            
                            if data_changed:
                                if first_train_changed and last_first_train_time is not None and last_output:
                                    if verbose:
                                        print(f"✓ First train changed: {last_first_train_time} → {current_first_train_time}", file=sys.stderr)
                                        print(f"Animating train departure...", file=sys.stderr)
                                    
                                    await animate_train_departure(state, rows, output, last_output)
                                    last_output = output
                                    
                                    if verbose:
                                        print(f"✓ Animation complete", file=sys.stderr)
                                else:
                                    if verbose:
                                        if first_train_changed:
                                            print(f"✓ Initial train data: {current_first_train_time}", file=sys.stderr)
                                        else:
                                            print(f"✓ Data changed (delay/platform/etc)", file=sys.stderr)
                                    
                                    await state.update(rows)
                                    last_output = output
                                    
                                    if verbose:
                                        print(f"✓ Screen updated", file=sys.stderr)
                                    await asyncio.sleep(3.0)
                            
                            last_first_train_time = current_first_train_time
                            
                            if first_train_has_departed:
                                if verbose:
                                    print(f"First train {current_first_train_time} departed, polling in {MIN_POLL_INTERVAL}s (waiting for API to update)", file=sys.stderr)
                                await asyncio.sleep(MIN_POLL_INTERVAL)
                                continue
                            elif seconds_until_first is None or seconds_until_first <= 0:
                                if verbose:
                                    print(f"Train at/past departure, polling in {MIN_POLL_INTERVAL}s", file=sys.stderr)
                                await asyncio.sleep(MIN_POLL_INTERVAL)
                                continue
                            else:
                                wait_time = max(MIN_POLL_INTERVAL, min(seconds_until_first, MAX_POLL_INTERVAL))
                                if verbose:
                                    print(f"Polling in {wait_time}s (until {current_first_train_time} scheduled departure)", file=sys.stderr)
                                await asyncio.sleep(wait_time)
                                continue
            else:
                if verbose:
                    print(f"Command failed: {stderr.decode()}", file=sys.stderr)
                
        except Exception as e:
            if verbose:
                print(f"Error running command: {e}", file=sys.stderr)
            
        await asyncio.sleep(interval)


def main():
    parser = argparse.ArgumentParser(
        description='Display text on Yeezer LED signs',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Simple text (auto-detects device)
  ipixel-output "Hello World"
  
  # Probe for devices
  ipixel-output --probe
  
   # Run command every 15 mins (900s)
   ipixel-output --exec "train-times --from PAD --to RDG --format led-3line" --interval 900

   # Football matches every 30 mins
   ipixel-output --exec "football-data --competition PL --format led-compact" --interval 1800

   # Auto-refresh when first train departs (dynamic timing)
   ipixel-output --exec "train-times --from TWY --to PAD --format led-legacy-duo --force-refresh" --refresh-when auto
  
  # Specific device
  ipixel-output --address BAA8... "Hello"
        """
    )
    
    parser.add_argument(
        'lines', 
        nargs='*', 
        help='Text lines to display'
    )
    
    parser.add_argument(
        '--json', 
        action='store_true',
        help='Parse input as JSON configuration'
    )
    
    parser.add_argument(
        '--brightness', 
        type=int, 
        default=80,
        help='Brightness level (1-100)'
    )
    
    parser.add_argument(
        '--address', 
        type=str, 
        default=None,
        help='Bluetooth device address (default: auto-detect)'
    )
    
    parser.add_argument(
        '--probe', 
        action='store_true',
        help='Scan for devices and exit'
    )
    
    parser.add_argument(
        '--exec', 
        type=str,
        help='Command to execute periodically to fetch content'
    )
    
    parser.add_argument(
        '--refresh-when',
        type=str,
        choices=['auto', 'fixed'],
        default='fixed',
        help='When to refresh: "auto" = refresh when first train departs (dynamic), "fixed" = use --interval (default: fixed)'
    )
    
    parser.add_argument(
        '--interval', 
        type=int, 
        default=900,
        help='Interval in seconds for --exec (default: 900)'
    )
    
    parser.add_argument(
        '--duration', 
        type=int, 
        default=None,
        help='Run for N seconds then exit (default: forever)'
    )
    
    parser.add_argument(
        '--verbose',
        action='store_true',
        help='Show detailed logging (default: show only terminal display)'
    )
    
    parser.add_argument(
        '--snake',
        action='store_true',
        help='Play Snake game on the display'
    )
    
    parser.add_argument(
        '--drivers',
        action='store_true',
        help='Run Drivers mode to manage sessions'
    )
    
    parser.add_argument(
        '--session-duration',
        type=int,
        default=300,
        help='Session duration in seconds for drivers mode (default: 300)'
    )
    parser.add_argument(
        '--grace-duration',
        type=int,
        default=120,
        help='Grace duration in seconds when adding a driver to an empty queue (default: 120)'
    )
    
    parser.add_argument(
        '--ws-uri',
        type=str,
        default=None,
        help='WebSocket server URI for snake mode (e.g., ws://localhost:4444)'
    )
    
    parser.add_argument(
        '--version',
        action='version',
        version='%(prog)s 0.1.0'
    )
    
    args = parser.parse_args()
    
    # Handle Probe
    import asyncio
    if args.probe:
        candidates = asyncio.run(find_devices())
        if not candidates:
            print("No compatible devices found.")
        else:
            print(f"Found {len(candidates)} devices:")
            for dev, adv in candidates:
                print(f"- {dev.name or 'Unknown'} ({dev.address}) RSSI: {adv.rssi}")
        return

    # Determine Address
    address = args.address
    terminal_only = False
    
    if address is None:
        # Auto-detect
        if args.verbose:
            print("Scanning for devices (timeout=3.0s)...", file=sys.stderr)
        candidates = asyncio.run(find_devices(timeout=3.0))
        if not candidates:
            if args.verbose:
                print("No devices found. Running in terminal-only mode.", file=sys.stderr)
            terminal_only = True
        elif len(candidates) == 1:
            address = candidates[0][0].address
            if args.verbose:
                print(f"Auto-selected device: {candidates[0][0].name} ({address})", file=sys.stderr)
        else:
            # Multiple devices
            if sys.stdin.isatty() and not read_stdin(): 
                # Interactive mode (no pipe input)
                address = select_device(candidates)
                if not address:
                    terminal_only = True
            else:
                # Non-interactive (piped input) - cannot ask user
                if args.verbose:
                    print("Error: Multiple devices found. Please specify --address.", file=sys.stderr)
                    for dev, _ in candidates:
                        print(f"- {dev.address} ({dev.name})", file=sys.stderr)
                    print("Running in terminal-only mode.", file=sys.stderr)
                terminal_only = True

    # Prepare Display State
    display_state = DisplayState()
    
    if args.snake:
        if args.verbose:
            print("Launching Snake game...", file=sys.stderr)
        
        async def main_loop():
            ws_uri = getattr(args, 'ws_uri', None)
            
            if ws_uri:
                if args.verbose:
                    print(f"Using WebSocket mode: {ws_uri}", file=sys.stderr)
                keyboard = AsyncKeyboardInput()
                await keyboard.start()
                try:
                    await snake_game_websocket_loop(
                        keyboard, 
                        ws_uri=ws_uri,
                        verbose=args.verbose,
                        terminal_only=terminal_only
                    )
                finally:
                    await keyboard.stop()
            else:
                client = None
                is_terminal_only = terminal_only
                
                if not is_terminal_only and address:
                    try:
                        if args.verbose:
                            print(f"Connecting to {address}...", file=sys.stderr)
                        from bleak import BleakClient
                        client = BleakClient(address, timeout=20.0)
                        await client.connect()
                        if args.verbose:
                            print("Connected!", file=sys.stderr)
                    except Exception as e:
                        if args.verbose:
                            print(f"Warning: Could not connect to device: {e}", file=sys.stderr)
                        client = None
                        is_terminal_only = True
                
                keyboard = AsyncKeyboardInput()
                await keyboard.start()
                
                try:
                    await snake_game_loop(keyboard, client, args.brightness, args.verbose)
                finally:
                    await keyboard.stop()
                    if client:
                        try:
                            await client.disconnect()
                        except:
                            pass
        
        try:
            asyncio.run(main_loop())
        except KeyboardInterrupt:
            pass
        return
    
    if args.drivers:
        if args.verbose:
            print("Launching Drivers mode...", file=sys.stderr)
            
        async def main_loop():
            keyboard = AsyncKeyboardInput()
            await keyboard.start()
            app = DriversApp(session_duration=args.session_duration, grace_duration=getattr(args, 'grace_duration', 120))
            await app.on_enter()
            
            tasks = []
            tasks.append(asyncio.create_task(display_loop(
                display_state,
                brightness=args.brightness,
                device_address=address or "",
                duration=args.duration,
                verbose=args.verbose,
                terminal_only=terminal_only,
                frame_delay=0.1
            )))
            
            tasks.append(asyncio.create_task(drivers_app_loop(app, display_state, keyboard)))
            
            try:
                await asyncio.gather(*tasks)
            finally:
                await keyboard.stop()
                await app.on_exit()
        
        try:
            asyncio.run(main_loop())
        except KeyboardInterrupt:
            pass
        return
    
    # Determine Initial Content
    stdin_input = read_stdin()
    
    if args.exec:
        # If exec mode, we start empty (or with placeholder) and let runner update
        refresh_mode = args.refresh_when if hasattr(args, 'refresh_when') else 'fixed'
        if args.verbose:
            print(f"Starting command runner: '{args.exec}' every {args.interval}s (mode: {refresh_mode})", file=sys.stderr)
        # We'll launch the runner task later
    else:
        # Standard input mode
        rows_data = []
        
        # Combined logic for initial parsing
        # Check stdin first
        if stdin_input:
             # If JSON flag is set OR looks like JSON
            if args.json or (stdin_input.strip().startswith('{') and stdin_input.strip().endswith('}')):
                try:
                    data = json.loads(stdin_input)
                    if 'brightness' in data:
                        args.brightness = data['brightness']
                    if 'address' in data:
                        address = data['address']
                    rows_data = parse_input_string(json.dumps(data)) # Reuse parser
                except json.JSONDecodeError:
                    print("Error: Invalid JSON input", file=sys.stderr)
                    sys.exit(1)
            else:
                rows_data = parse_input_string(stdin_input)
        
        elif args.lines:
            rows_data = [{"text": line} for line in args.lines]
        
        if not rows_data and not args.exec:
            parser.print_help()
            sys.exit(1)
            
        asyncio.run(display_state.update(rows_data))

     # Main Async Loop
    async def main_loop():
        tasks = []
        
        # Determine frame delay: snake game is fast (pixel rendering), others are slower (text)
        frame_delay = 0.1 if args.snake else 0.5
        
        # Display Task
        tasks.append(asyncio.create_task(display_loop(
            display_state,
            brightness=args.brightness,
            device_address=address or "",
            duration=args.duration,
            verbose=args.verbose,
            terminal_only=terminal_only,
            frame_delay=frame_delay
        )))
        
        # Command Runner Task
        if args.exec:
            # Determine refresh mode
            refresh_mode = getattr(args, 'refresh_when', 'fixed')
            
            # Run once immediately
            # Actually command_runner loop does run, wait, run...
            # We want immediate execution. 
            # I'll modify command_runner to run immediately.
            # No, creating the task starts it.
            # But the loop has `sleep` at the end or start?
            # My impl has sleep at the end. So it runs immediately. Good.
            tasks.append(asyncio.create_task(command_runner(
                display_state, 
                args.exec, 
                args.interval,
                refresh_mode,
                args.verbose
            )))
            
        await asyncio.gather(*tasks)

    try:
        asyncio.run(main_loop())
    except KeyboardInterrupt:
        pass
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()
