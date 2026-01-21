"""
Unified WebSocket vs BLE mode manager for all display apps.

Manages mode selection, server lifecycle, and applies mode to all commands.
"""

import asyncio
import sys
from typing import Optional, Literal
from .websocket_server import WebSocketServerManager


class DisplayModeManager:
    """
    Manages display mode (WebSocket or BLE) for entire menu session.
    
    Features:
    - Single mode selection applies to all apps
    - Server starts once and serves all apps
    - Device discovered once and remembered
    - Automatic cleanup on menu exit
    """
    
    def __init__(self):
        self.mode: Optional[Literal["websocket", "ble"]] = None
        self.server_manager: Optional[WebSocketServerManager] = None
        self.device_address: Optional[str] = None
    
    async def setup_mode(self) -> bool:
        """
        Show mode selection menu and set up for entire session.
        
        Returns True if mode selected successfully, False if user cancels.
        """
        print("\n" + "="*50)
        print("🎮 Display Mode Selection")
        print("="*50)
        print("\n1. WebSocket (🚀 Recommended - Fast)")
        print("   • 96.8% smaller data transfer")
        print("   • Auto-discovery of device")
        print("   • Single server for all apps")
        print("\n2. BLE (Original)")
        print("   • Direct Bluetooth connection")
        print("   • No server needed")
        print("\nq. Back to menu\n")
        
        choice = input("Select mode (1-2, q to go back): ").strip().lower()
        
        if choice == 'q':
            return False
        elif choice == '1':
            self.mode = "websocket"
            self.server_manager = WebSocketServerManager()
            
            if not await self.server_manager.discover_device():
                return False
            
            self.device_address = self.server_manager.device_address
            
            if not await self.server_manager.start(verbose=False):
                print("❌ Failed to start WebSocket server", file=sys.stderr)
                return False
            
            print(f"✅ WebSocket server ready at {self.server_manager.uri}", file=sys.stderr)
            return True
        
        elif choice == '2':
            self.mode = "ble"
            return True
        else:
            print("❌ Invalid option")
            input("\nPress Enter to continue...")
            return await self.setup_mode()
    
    def get_mode(self) -> Optional[Literal["websocket", "ble"]]:
        """Get currently selected mode."""
        return self.mode
    
    def get_websocket_uri(self) -> Optional[str]:
        """Get WebSocket URI if in WebSocket mode."""
        if self.mode == "websocket" and self.server_manager:
            return self.server_manager.uri
        return None
    
    def is_websocket_mode(self) -> bool:
        """Check if in WebSocket mode."""
        return self.mode == "websocket"
    
    def cleanup(self):
        """Stop server and clean up."""
        if self.server_manager:
            self.server_manager.stop(verbose=False)
            self.mode = None
            self.server_manager = None


global_mode_manager = DisplayModeManager()


def get_mode_manager() -> DisplayModeManager:
    """Get global mode manager instance."""
    return global_mode_manager


async def setup_display_mode() -> bool:
    """Set up display mode for menu session."""
    return await global_mode_manager.setup_mode()


def get_display_mode() -> Optional[Literal["websocket", "ble"]]:
    """Get current display mode."""
    return global_mode_manager.get_mode()


def get_websocket_uri() -> Optional[str]:
    """Get WebSocket URI if available."""
    return global_mode_manager.get_websocket_uri()


def is_websocket_mode() -> bool:
    """Check if using WebSocket mode."""
    return global_mode_manager.is_websocket_mode()


def cleanup_mode():
    """Clean up mode manager on menu exit."""
    global_mode_manager.cleanup()
