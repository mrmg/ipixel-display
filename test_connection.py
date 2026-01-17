#!/usr/bin/env python3
"""
Test script to verify WebSocketDisplayClient works correctly.
Usage: python test_connection.py <device-address>
"""

import asyncio
import sys
from src.ipixel_display.websocket_client import WebSocketDisplayClient


async def test_connection(device_address: str):
    print(f"Testing connection to {device_address}...")
    
    try:
        async with WebSocketDisplayClient(device_address, verbose=True) as client:
            print("\n✓ Connection successful!")
            
            print("\nTesting send_text...")
            result = await client.send_text("Hello iPIXEL!", animation=1, speed=100)
            print(f"✓ send_text result: {result}")
            
            await asyncio.sleep(2)
            
            print("\nTesting brightness...")
            result = await client.set_brightness(50)
            print(f"✓ set_brightness result: {result}")
            
            print("\n✓ All tests passed!")
            
    except Exception as e:
        print(f"\n✗ Error: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    return 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python test_connection.py <device-address>")
        print("Example: python test_connection.py BAA8146C-60CD-D883-1D72-46FA34E210AE")
        sys.exit(1)
    
    device_address = sys.argv[1]
    sys.exit(asyncio.run(test_connection(device_address)))
