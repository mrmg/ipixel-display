"""
WebSocket server management for ipixel-menu.

Handles starting/stopping pypixelcolor WebSocket server and device discovery.
"""

import subprocess
import asyncio
import sys
import time
from typing import Optional, Tuple
from pathlib import Path


class WebSocketServerManager:
    """Manages pypixelcolor WebSocket server lifecycle."""
    
    def __init__(self, device_address: Optional[str] = None, host: str = "localhost", port: int = 4444):
        self.device_address = device_address
        self.host = host
        self.port = port
        self.process = None
        self.uri = f"ws://{host}:{port}"
    
    async def discover_device(self) -> bool:
        """
        Discover LED device via BLE and store address.
        
        Returns True if device found/selected, False otherwise.
        """
        try:
            from .discovery import find_devices
            if sys.stderr:
                print("🔍 Scanning for devices...", file=sys.stderr)
            
            candidates = await find_devices(timeout=3.0)
            
            if not candidates:
                print("❌ No devices found", file=sys.stderr)
                return False
            
            if len(candidates) == 1:
                self.device_address = candidates[0][0].address
                name = candidates[0][0].name or "Unknown"
                if sys.stderr:
                    print(f"✅ Found device: {name} ({self.device_address})", file=sys.stderr)
                return True
            else:
                print(f"Found {len(candidates)} devices:")
                for i, (dev, _) in enumerate(candidates, 1):
                    print(f"  {i}. {dev.name or 'Unknown'} ({dev.address})")
                
                while True:
                    try:
                        choice = input("Select device (number): ").strip()
                        idx = int(choice) - 1
                        if 0 <= idx < len(candidates):
                            self.device_address = candidates[idx][0].address
                            return True
                        print("Invalid selection")
                    except ValueError:
                        print("Please enter a number")
        except Exception as e:
            if sys.stderr:
                print(f"❌ Device discovery failed: {e}", file=sys.stderr)
            return False
    
    async def start(self, verbose: bool = False) -> bool:
        """Start WebSocket server."""
        device_address = self.device_address
        
        if not device_address:
            device_address = await self.discover_device()
            if not device_address:
                return False
        
        try:
            if verbose and sys.stderr:
                print(f"🚀 Starting WebSocket server on {self.uri}", file=sys.stderr)
                print(f"   Device: {device_address}", file=sys.stderr)
                print(f"   [LOG] Building command...", file=sys.stderr)
            
            cmd = [
                "python", "-m", "pypixelcolor.websocket",
                "-a", device_address,
                "--host", self.host,
                "--port", str(self.port)
            ]
            
            if verbose and sys.stderr:
                print(f"   [LOG] Command: {' '.join(cmd)}", file=sys.stderr)
                print(f"   [LOG] Creating subprocess...", file=sys.stderr)
            
            self.process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            
            if verbose and sys.stderr:
                print(f"   [LOG] Process created with PID: {self.process.pid}", file=sys.stderr)
                print(f"   [LOG] Waiting 1 second for server to stabilize...", file=sys.stderr)
            
            await asyncio.sleep(1)
            
            poll_result = self.process.poll()
            if verbose and sys.stderr:
                print(f"   [LOG] Process poll result: {poll_result}", file=sys.stderr)
                if poll_result is None:
                    print(f"   [LOG] ✅ Process still running (poll=None)", file=sys.stderr)
                else:
                    print(f"   [LOG] ❌ Process exited with code: {poll_result}", file=sys.stderr)
            
            if poll_result is not None:
                stdout, stderr = self.process.communicate()
                if verbose and sys.stderr:
                    print(f"   [LOG] Process stdout: {stdout}", file=sys.stderr)
                    print(f"   [LOG] Process stderr: {stderr}", file=sys.stderr)
                print(f"❌ Server failed to start: {stderr}", file=sys.stderr)
                return False
            
            if verbose and sys.stderr:
                print(f"   [LOG] Waiting additional 1 second for server to be fully ready...", file=sys.stderr)
            
            await asyncio.sleep(1)
            
            poll_result = self.process.poll()
            if verbose and sys.stderr:
                print(f"   [LOG] Final poll result: {poll_result}", file=sys.stderr)
            
            if poll_result is not None:
                stdout, stderr = self.process.communicate()
                if verbose and sys.stderr:
                    print(f"   [LOG] Process exited after second wait", file=sys.stderr)
                    print(f"   [LOG] stdout: {stdout}", file=sys.stderr)
                    print(f"   [LOG] stderr: {stderr}", file=sys.stderr)
                print(f"❌ Server failed to stay running: {stderr}", file=sys.stderr)
                return False
            
            if sys.stderr:
                print(f"✅ WebSocket server ready at {self.uri}", file=sys.stderr)
                if verbose:
                    print(f"   [LOG] Server startup complete and verified", file=sys.stderr)
            return True
        
        except FileNotFoundError as e:
            if verbose and sys.stderr:
                print(f"   [LOG] FileNotFoundError: {e}", file=sys.stderr)
            print("❌ pypixelcolor not installed. Install with: pip install pypixelcolor", file=sys.stderr)
            return False
        except Exception as e:
            if verbose and sys.stderr:
                print(f"   [LOG] Exception during start: {type(e).__name__}: {e}", file=sys.stderr)
                import traceback
                traceback.print_exc(file=sys.stderr)
            print(f"❌ Failed to start server: {e}", file=sys.stderr)
            return False
    
    def stop(self, verbose: bool = False):
        """Stop WebSocket server."""
        if self.process:
            try:
                self.process.terminate()
                try:
                    self.process.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    self.process.kill()
                
                if verbose and sys.stderr:
                    print("✅ WebSocket server stopped", file=sys.stderr)
            except Exception as e:
                if verbose and sys.stderr:
                    print(f"⚠️  Error stopping server: {e}", file=sys.stderr)
            finally:
                self.process = None
    
    def is_running(self) -> bool:
        """Check if server is running."""
        return self.process is not None and self.process.poll() is None


async def launch_snake_with_websocket(
    device_address: Optional[str] = None,
    brightness: int = 80,
    verbose: bool = False,
    ws_host: str = "localhost",
    ws_port: int = 4444
) -> int:
    """
    Start WebSocket server and launch snake game.
    
    Args:
        device_address: Device MAC address (auto-discover if None)
        brightness: LED brightness (1-100)
        verbose: Show verbose output
        ws_host: WebSocket server host
        ws_port: WebSocket server port
    
    Returns:
        Exit code
    """
    import shutil
    from pathlib import Path
    
    manager = WebSocketServerManager(device_address, ws_host, ws_port)
    
    try:
        if not await manager.start(verbose):
            return 1
        
        ipixel_path = shutil.which("ipixel-output") or str(Path.home() / ".local" / "bin" / "ipixel-output")
        
        if not Path(ipixel_path).exists():
            print(f"❌ ipixel-output not found at {ipixel_path}", file=sys.stderr)
            return 1
        
        cmd = [
            ipixel_path,
            "--snake",
            "--ws-uri", manager.uri,
            "--brightness", str(brightness),
        ]
        
        if verbose:
            cmd.append("--verbose")
            print(f"Running: {' '.join(cmd)}", file=sys.stderr)
        
        import os
        result = subprocess.run(cmd, env=os.environ.copy(), capture_output=True, text=True)
        
        if result.returncode != 0 and result.stderr:
            print(f"❌ Game error: {result.stderr}", file=sys.stderr)
        
        return result.returncode
    
    except KeyboardInterrupt:
        if sys.stderr:
            print("\n⏹️  Game stopped", file=sys.stderr)
        return 0
    except Exception as e:
        print(f"❌ Error: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc(file=sys.stderr)
        return 1
    finally:
        manager.stop(verbose)


def launch_snake_websocket(
    device_address: Optional[str] = None,
    brightness: int = 80,
    verbose: bool = False
) -> int:
    """
    Synchronous wrapper for launch_snake_with_websocket.
    
    Suitable for subprocess.run() calls from menu.
    """
    try:
        return asyncio.run(
            launch_snake_with_websocket(device_address, brightness, verbose)
        )
    except KeyboardInterrupt:
        return 0
