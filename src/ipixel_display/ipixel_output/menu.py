#!/usr/bin/env python3
"""
Interactive menu system for ipixel-output.

Provides a CLI menu to launch different apps (football-data, train-times, envoyer-monitor, snake)
on the LED display. User can press 'q' to quit the display and return to the menu.
"""

import subprocess
import sys
import shutil
import os
from typing import Optional, Tuple
from pathlib import Path
import asyncio

try:
    from .mode_manager import (
        setup_display_mode, 
        get_display_mode, 
        get_websocket_uri, 
        is_websocket_mode,
        cleanup_mode
    )
except ImportError:
    setup_display_mode = None
    get_display_mode = None
    get_websocket_uri = None
    is_websocket_mode = None
    cleanup_mode = None

try:
    from .websocket_display import send_text_via_websocket
except ImportError:
    send_text_via_websocket = None

try:
    from dotenv import load_dotenv
except ImportError:
    load_dotenv = None

# Load .env file if it exists
# Try multiple locations: current directory, home directory, project root
env_paths = [
    Path(".env"),
    Path.home() / ".env",
    Path(__file__).resolve().parents[2] / ".env",
]

for env_path in env_paths:
    if env_path.exists():
        if load_dotenv:
            load_dotenv(env_path)
        break


def get_env_var(var_name: str, default: str = "") -> str:
    """Get environment variable, checking both os.environ and .env file."""
    return os.getenv(var_name, default)


def find_command(cmd_name: str) -> Optional[str]:
    """Find command in PATH or common install locations."""
    # Try PATH first
    path = shutil.which(cmd_name)
    if path:
        return path
    
    # Try common locations
    common_paths = [
        f"/home/mrmg/.local/bin/{cmd_name}",
        f"/usr/local/bin/{cmd_name}",
        f"/usr/bin/{cmd_name}",
    ]
    
    for path in common_paths:
        if Path(path).exists():
            return path
    
    return None


def get_ipixel_output_path() -> str:
    """Get path to ipixel-output command."""
    path = find_command("ipixel-output")
    if not path:
        raise FileNotFoundError("ipixel-output command not found. Please install ipixel-output.")
    return path


def get_football_data_path() -> str:
    """Get path to football-data command."""
    path = find_command("football-data")
    if not path:
        raise FileNotFoundError("football-data command not found. Please install football-data.")
    return path


def get_train_times_path() -> str:
    """Get path to train-times command."""
    path = find_command("train-times")
    if not path:
        raise FileNotFoundError("train-times command not found. Please install train-times.")
    return path


def get_envoyer_monitor_path() -> str:
    """Get path to envoyer-monitor command."""
    path = find_command("envoyer-monitor")
    if not path:
        raise FileNotFoundError("envoyer-monitor command not found. Please install envoyer-monitor.")
    return path


def launch_display(exec_cmd: str, brightness: int = 80, verbose: bool = False) -> int:
    """
    Launch ipixel-output with the given command.
    
    Args:
        exec_cmd: Command to execute for display content
        brightness: LED brightness (1-100)
        verbose: Show verbose output
    
    Returns:
        Exit code from ipixel-output
    """
    try:
        ipixel_path = get_ipixel_output_path()
        
        if is_websocket_mode is not None and is_websocket_mode():
            result = subprocess.run(exec_cmd, shell=True, capture_output=True, text=True)
            if result.returncode == 0 and result.stdout:
                text_output = result.stdout.strip().replace('\n', ' ')
                
                if send_text_via_websocket is not None and get_websocket_uri is not None:
                    ws_uri = get_websocket_uri()
                    if ws_uri:
                        if verbose:
                            print(f"📡 Sending text via WebSocket: {ws_uri}", file=sys.stderr)
                        success = send_text_via_websocket(ws_uri, text_output, speed=80, verbose=verbose)
                        return 0 if success else 1
                
                cmd = [ipixel_path, text_output, "--brightness", str(brightness)]
                if verbose:
                    cmd.append("--verbose")
                result = subprocess.run(cmd, env=os.environ.copy(), capture_output=True, text=True)
            return result.returncode
        
        cmd = [
            ipixel_path,
            "--exec", exec_cmd,
            "--interval", "60",
            "--brightness", str(brightness),
        ]
        
        if verbose:
            cmd.append("--verbose")
        
        result = subprocess.run(cmd, env=os.environ.copy(), capture_output=True, text=True)
        
        if result.returncode != 0 and result.stderr:
            print(f"❌ Error: {result.stderr}", file=sys.stderr)
        
        return result.returncode
    except FileNotFoundError as e:
        print(f"❌ Error: {e}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\n⏹️  Display stopped", file=sys.stderr)
        return 0


def launch_snake(brightness: int = 80, verbose: bool = False, use_websocket: bool = True) -> int:
    """
    Launch snake game using current display mode.
    
    Args:
        brightness: LED brightness (1-100)
        verbose: Show verbose output
        use_websocket: Use WebSocket mode (server already running from menu)
    
    Returns:
        Exit code from ipixel-output
    """
    try:
        ipixel_path = get_ipixel_output_path()
        cmd = [
            ipixel_path,
            "--snake",
            "--brightness", str(brightness),
        ]
        
        if use_websocket and get_websocket_uri is not None:
            ws_uri = get_websocket_uri()
            if ws_uri:
                cmd.extend(["--ws-uri", ws_uri])
                if verbose:
                    print(f"🎮 Starting Snake with WebSocket: {ws_uri}", file=sys.stderr)
        
        if verbose:
            cmd.append("--verbose")
        
        result = subprocess.run(cmd, env=os.environ.copy(), capture_output=True, text=True)
        
        if result.returncode != 0 and result.stderr:
            print(f"❌ Error: {result.stderr}", file=sys.stderr)
        
        return result.returncode
    except FileNotFoundError as e:
        print(f"❌ Error: {e}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\n⏹️  Game stopped", file=sys.stderr)
        return 0


def launch_drivers(brightness: int = 80, verbose: bool = False) -> int:
    """
    Launch drivers mode.
    
    Args:
        brightness: LED brightness (1-100)
        verbose: Show verbose output
    
    Returns:
        Exit code from ipixel-output
    """
    try:
        ipixel_path = get_ipixel_output_path()
        cmd = [
            ipixel_path,
            "--drivers",
            "--brightness", str(brightness),
        ]
        
        if verbose:
            cmd.append("--verbose")
        
        # Use subprocess.run without capture_output to allow interactive input
        result = subprocess.run(cmd, env=os.environ.copy())
        
        return result.returncode
    except FileNotFoundError as e:
        print(f"❌ Error: {e}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\n⏹️  Drivers mode stopped", file=sys.stderr)
        return 0


def menu_football_data() -> bool:
    """
    Football Data submenu.
    
    Returns:
        True to continue menu loop, False to exit
    """
    try:
        football_data_path = get_football_data_path()
        
        print("\n⚽ Football Data Options\n")
        print("1. Interactive (pick live match)")
        print("2. Demo (test with sample data)")
        print("q. Back to menu\n")
        
        choice = input("Select option (1-2, q to go back): ").strip().lower()
        
        if choice == 'q':
            return True
        elif choice == '1':
            print(f"\n📺 Launching interactive football display")
            print("Press 'q' to return to menu\n")
            
            exec_cmd = f"{football_data_path} --interactive"
            launch_display(exec_cmd)
            return True
        elif choice == '2':
            demo_cmd = (
                "python3 -c \"import sys; "
                "lines = ["
                "'[left][red]Manchester Uni[/red][/left] [right][amber]02[/amber][/right]', "
                "'[left][white]Tottenham Hots[/white][/left] [right][amber]01[/amber][/right]', "
                "'[left][amber]67:00[/amber][/left] João Pedro Gonçalves"
                "]; "
                "print(chr(10).join(lines))\""
            )
            
            print(f"\n📺 Launching demo football display")
            print("Press 'q' to return to menu\n")
            
            launch_display(demo_cmd)
            return True
        else:
            print("❌ Invalid option")
            input("\nPress Enter to continue...")
            return True
    except FileNotFoundError as e:
        print(f"❌ Error: {e}", file=sys.stderr)
        input("\nPress Enter to continue...")
        return True
    except KeyboardInterrupt:
        print("\n⏹️  Cancelled", file=sys.stderr)
        return True


def menu_train_times() -> bool:
    """
    Train Times submenu.
    
    Returns:
        True to continue menu loop, False to exit
    """
    print("\n🚂 Train Times Configuration\n")
    
    try:
        from_station = input("From station (CRS code, e.g., PAD): ").strip().upper()
        if not from_station:
            print("❌ Station code required")
            input("\nPress Enter to continue...")
            return True
        
        to_station = input("To station (CRS code, e.g., RDG): ").strip().upper()
        if not to_station:
            print("❌ Station code required")
            input("\nPress Enter to continue...")
            return True
        
        num_trains = input("Number of trains to show (default: 2): ").strip()
        try:
            num_trains = int(num_trains) if num_trains else 2
        except ValueError:
            num_trains = 2
        
        train_times_path = get_train_times_path()
        
        # Build the command
        exec_cmd = f"{train_times_path} --from {from_station} --to {to_station} --num {num_trains} --format led-legacy-duo"
        
        print(f"\n📡 Launching train times display: {from_station} → {to_station}")
        print("Press 'q' to return to menu\n")
        
        launch_display(exec_cmd)
        return True  # Return to main menu
    
    except KeyboardInterrupt:
        print("\n⏹️  Cancelled", file=sys.stderr)
        return True
    except FileNotFoundError as e:
        print(f"❌ Error: {e}", file=sys.stderr)
        input("\nPress Enter to continue...")
        return True


def menu_envoyer_monitor() -> bool:
    """
    Envoyer Monitor submenu.
    
    Returns:
        True to continue menu loop, False to exit
    """
    print("\n📦 Envoyer Monitor Configuration\n")
    
    try:
        envoyer_path = get_envoyer_monitor_path()
        
        token = get_env_var("ENVOYER_API_TOKEN")
        project = get_env_var("ENVOYER_PROJECT_ID")
        
        if not token or not project:
            print("⚠️  Envoyer credentials not configured")
            print("   Set ENVOYER_API_TOKEN and ENVOYER_PROJECT_ID environment variables")
            input("\nPress Enter to continue...")
            return True
        
        exec_cmd = f"{envoyer_path} --format led-colored"
        
        print(f"📡 Launching deployment monitor (updates every 60s)")
        print("Press 'q' to return to menu\n")
        
        launch_display(exec_cmd)
        return True  # Return to main menu
    
    except KeyboardInterrupt:
        print("\n⏹️  Cancelled", file=sys.stderr)
        return True
    except FileNotFoundError as e:
        print(f"❌ Error: {e}", file=sys.stderr)
        input("\nPress Enter to continue...")
        return True


def menu_test_websocket() -> bool:
    """
    Test WebSocket connection by sending messages to display.
    
    Returns:
        True to continue menu loop, False to exit
    """
    mode = get_display_mode() if get_display_mode is not None else None
    
    if mode != "websocket":
        print("\n⚠️  WebSocket test requires WebSocket mode")
        print("   Current mode: BLE")
        print("   Please select WebSocket mode first (press 'm')")
        input("\nPress Enter to continue...")
        return True
    
    print("\n🧪 Testing WebSocket Connection\n")
    print("This will:")
    print("  1. Send a 'READY' message to the display")
    print("  2. Ask you to confirm you see it")
    print("  3. Send your selected app name")
    print("\nMake sure your display is powered on!\n")
    
    input("Press Enter to start test...")
    
    try:
        import subprocess
        result = subprocess.run(
            [sys.executable, "test_websocket_connection.py"],
            cwd=str(Path(__file__).parent.parent.parent),
            capture_output=False
        )
        return True
    except Exception as e:
        print(f"❌ Test failed: {e}")
        input("\nPress Enter to continue...")
        return True


def menu_snake() -> bool:
    """
    Snake Game menu.
    
    Returns:
        True to continue menu loop, False to exit
    """
    mode = get_display_mode() if get_display_mode is not None else None
    mode_label = "🚀 WebSocket" if mode == "websocket" else "📡 BLE"
    
    print("\n🐍 Snake Game")
    print(f"   Mode: {mode_label}\n")
    print("Controls:")
    print("  Arrow Keys - Move")
    print("  q - Quit game and return to menu\n")
    
    try:
        input("Press Enter to start...")
        
        use_websocket = (mode == "websocket")
        launch_snake(use_websocket=use_websocket)
        return True
    except KeyboardInterrupt:
        print("\n⏹️  Game stopped", file=sys.stderr)
        return True





def menu_drivers() -> bool:
    """
    Drivers Mode menu.
    
    Returns:
        True to continue menu loop, False to exit
    """
    print("\n🏎️  Drivers Mode")
    print("   Manage driver sessions and queue\n")
    print("Controls:")
    print("  Type name and press Enter to add driver")
    print("  q - Quit and return to menu\n")
    
    try:
        input("Press Enter to start...")
        launch_drivers()
        return True
    except KeyboardInterrupt:
        print("\n⏹️  Stopped", file=sys.stderr)
        return True


async def main_menu() -> bool:
    """
    Display main menu and handle selection.
    
    Returns:
        True to continue loop, False to exit
    """
    mode = get_display_mode() if get_display_mode is not None else None
    mode_label = "🚀 WebSocket" if mode == "websocket" else "📡 BLE"
    
    print("\n" + "=" * 50)
    print("⚽ iPIXEL Display Menu")
    print(f"   Display Mode: {mode_label}")
    print("=" * 50)
    print("\n1. ⚽ Football Data")
    print("2. 🚂 Train Times")
    print("3. 📦 Envoyer Monitor")
    print("4. 🐍 Snake Game")
    print("5. 🏎️  Drivers Mode")
    print("\nt. 🧪 Test WebSocket Connection")
    print("m. Change display mode")
    print("q. Quit\n")
    
    choice = input("Select option (1-5, t for test, m for mode, q to quit): ").strip().lower()
    
    if choice == 'q':
        return False
    elif choice == '1':
        return menu_football_data()
    elif choice == '2':
        return menu_train_times()
    elif choice == '3':
        return menu_envoyer_monitor()
    elif choice == '4':
        return menu_snake()
    elif choice == '5':
        return menu_drivers()
    elif choice == 't':
        return menu_test_websocket()
    elif choice == 'm':
        if setup_display_mode is not None:
            await setup_display_mode()
        return True
    else:
        print("❌ Invalid option. Please select 1-4, t, m, or q to quit.")
        input("\nPress Enter to continue...")
        return True


def main():
    """Main entry point for the menu system."""
    async def main_async():
        try:
            if setup_display_mode and not await setup_display_mode():
                print("\n❌ Failed to set up display mode")
                return 1
            
            while await main_menu():
                pass
            
            print("\n👋 Goodbye!\n")
            return 0
        except KeyboardInterrupt:
            print("\n\n⏹️  Menu interrupted by user")
            return 0
        except Exception as e:
            print(f"\n❌ Error: {e}", file=sys.stderr)
            return 1
        finally:
            if cleanup_mode:
                cleanup_mode()
    
    try:
        exit_code = asyncio.run(main_async())
        sys.exit(exit_code)
    except KeyboardInterrupt:
        if cleanup_mode:
            cleanup_mode()
        sys.exit(0)


if __name__ == '__main__':
    main()
