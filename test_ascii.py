#!/usr/bin/env python3
"""Test script for ASCII display mode.

Run with: python test_ascii.py
"""

import asyncio
from src.ipixel_display.websocket_client import WebSocketDisplayClient
from src.ipixel_display.input_handler import AsyncKeyboardInput


async def test_ascii_display():
    """Test ASCII display functionality."""
    print("Testing ASCII Display Mode")
    print("=" * 50)
    print()
    
    # Create client in ASCII-only mode
    client = WebSocketDisplayClient(
        device_address="test-ascii",
        verbose=True,
        ascii_enabled=True,
        ascii_only=True
    )
    
    keyboard = AsyncKeyboardInput()
    await keyboard.start()
    
    try:
        await client.connect()
        
        # Test 1: Draw some pixels
        print("Test 1: Drawing colored pixels...")
        client.set_log_message("Test 1: Drawing colored pixels")
        
        # Draw a rainbow gradient
        for y in range(19):  # Only use first 19 lines (last is reserved)
            for x in range(64):
                r = int((x / 64) * 255)
                g = int((y / 19) * 255)
                b = 128
                hex_color = f"{r:02x}{g:02x}{b:02x}"
                await client.set_pixel(x, y, hex_color)
        
        await asyncio.sleep(2)
        
        # Test 2: Draw a bouncing box
        print("\nTest 2: Bouncing box (press Q to quit)...")
        client.set_log_message("Test 2: Bouncing box - Press Q to quit")
        
        box_x, box_y = 0, 0
        dx, dy = 1, 1
        box_size = 5
        
        for _ in range(500):  # Run for ~5 seconds
            key = keyboard.get_key()
            if key == 'QUIT':
                break
            
            # Clear previous position
            for by in range(box_size):
                for bx in range(box_size):
                    if 0 <= box_x + bx < 64 and 0 <= box_y + by < 19:
                        await client.set_pixel(box_x + bx, box_y + by, "000000")
            
            # Update position
            box_x += dx
            box_y += dy
            
            # Bounce off walls
            if box_x <= 0 or box_x + box_size >= 64:
                dx = -dx
                box_x = max(0, min(box_x, 64 - box_size))
            if box_y <= 0 or box_y + box_size >= 19:
                dy = -dy
                box_y = max(0, min(box_y, 19 - box_size))
            
            # Draw new position
            for by in range(box_size):
                for bx in range(box_size):
                    if 0 <= box_x + bx < 64 and 0 <= box_y + by < 19:
                        await client.set_pixel(box_x + bx, box_y + by, "00ff00")
            
            client.set_log_message(f"Box position: ({box_x}, {box_y}) - Press Q to quit")
            await asyncio.sleep(0.01)
        
        # Test 3: Display text
        print("\nTest 3: Sending text...")
        await client.send_text("Hello ASCII!")
        await asyncio.sleep(2)
        
        print("\nAll tests completed!")
        
    finally:
        await keyboard.stop()
        await client.disconnect()


if __name__ == "__main__":
    try:
        asyncio.run(test_ascii_display())
    except KeyboardInterrupt:
        print("\nTest interrupted by user")
