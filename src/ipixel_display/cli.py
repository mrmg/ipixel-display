import asyncio
import argparse
import sys
from .websocket_client import WebSocketDisplayClient
from .menu import MenuSystem
from .discovery import find_devices, select_device
from .drivers_app import DriversApp
from .input_handler import AsyncKeyboardInput


async def main_async(args):
    device_address = args.device_address
    
    # Determine mode based on flags
    # --ascii only = ASCII-only mode (no hardware)
    # --scan only (or --device-address) = Hardware only
    # --ascii --scan = Both (mirror mode)
    ascii_only = args.ascii and not args.scan and not args.device_address
    
    # Only scan/connect to hardware if --scan or --device-address provided
    if args.scan or args.device_address:
        if args.scan:
            devices = await find_devices(timeout=args.scan_timeout)
            device_address = select_device(devices)
            
            if not device_address:
                print("No device selected. Exiting.")
                return 1
    else:
        # ASCII-only mode, use dummy address
        device_address = "ascii-mode"
    
    async with WebSocketDisplayClient(
        device_address, 
        verbose=args.verbose,
        ascii_enabled=args.ascii,
        ascii_only=ascii_only
    ) as client:
        if args.brightness and not ascii_only:
            await client.set_brightness(args.brightness)
        
        if args.drivers:
            app = DriversApp(client, verbose=args.verbose, session_duration=args.session_duration, grace_duration=args.grace_duration)
            keyboard = AsyncKeyboardInput()
            await keyboard.start()
            try:
                await app.run(keyboard)
            finally:
                await keyboard.stop()
            return 0

        menu = MenuSystem(client, verbose=args.verbose, demo_mode=args.demo)

        print("iPIXEL Display Menu")
        print("===================")
        if args.demo:
            print("Mode: Demo (presentation mode)")
        elif args.ascii and (args.scan or args.device_address):
            print("Mode: ASCII + Hardware (mirror)")
        elif args.ascii:
            print("Mode: ASCII-only (no hardware)")
        else:
            print("Mode: Hardware only")
        print("Use LEFT/RIGHT arrow keys to navigate")
        print("Press 'q' to quit")
        print()
        
        await menu.run()
    
    return 0


def main():
    parser = argparse.ArgumentParser(
        description="iPIXEL Display - WebSocket menu system for LED displays"
    )
    parser.add_argument(
        "--device-address",
        help="Bluetooth device address (e.g., BAA8146C-60CD-D883-1D72-46FA34E210AE)"
    )
    parser.add_argument(
        "--scan",
        action="store_true",
        help="Scan for available Bluetooth devices"
    )
    parser.add_argument(
        "--scan-timeout",
        type=float,
        default=5.0,
        metavar="SECONDS",
        help="Bluetooth scan timeout in seconds (default: 5.0)"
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
        "--brightness",
        type=int,
        metavar="LEVEL",
        help="Set brightness level (0-100)"
    )
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Enable verbose output"
    )
    parser.add_argument(
        "--ascii",
        action="store_true",
        help="Enable ASCII display mode in terminal"
    )
    parser.add_argument(
        "--demo",
        action="store_true",
        help="Enable demo mode with custom menu for presentations"
    )
    parser.add_argument(
        "--drivers",
        action="store_true",
        help="Launch Drivers mode directly"
    )

    args = parser.parse_args()
    
    # Validate: Need either --ascii, --scan, or --device-address
    if not args.ascii and not args.scan and not args.device_address:
        parser.error("At least one of --ascii, --scan, or --device-address must be provided")
    
    try:
        return asyncio.run(main_async(args))
    except KeyboardInterrupt:
        print("\nExiting...")
        return 0
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
