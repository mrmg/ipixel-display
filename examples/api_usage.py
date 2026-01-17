#!/usr/bin/env python3
"""
Examples of using the WebSocketDisplayClient API.
"""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from ipixel_display.websocket_client import WebSocketDisplayClient
from pypixelcolor.commands import set_power, clear


async def example_basic_text(device_address: str):
    """Send basic text to the display."""
    async with WebSocketDisplayClient(device_address, verbose=True) as client:
        await client.send_text(
            text="Hello World!",
            animation=1,
            speed=100,
            color="ff0000"
        )


async def example_brightness_control(device_address: str):
    """Demonstrate brightness control."""
    async with WebSocketDisplayClient(device_address, verbose=True) as client:
        await client.send_text("Testing brightness...")
        
        for brightness in [100, 75, 50, 25, 50, 75, 100]:
            print(f"Setting brightness to {brightness}%")
            await client.set_brightness(brightness)
            await asyncio.sleep(1)


async def example_animations(device_address: str):
    """Cycle through different text animations."""
    async with WebSocketDisplayClient(device_address, verbose=True) as client:
        animations = [
            (0, "Static"),
            (1, "Scroll Left"),
            (2, "Scroll Right"),
            (5, "Flash"),
            (6, "Fade In"),
            (7, "Fade Out"),
        ]
        
        for anim_id, anim_name in animations:
            print(f"Animation: {anim_name}")
            await client.send_text(
                text=f"{anim_name}",
                animation=anim_id,
                speed=80
            )
            await asyncio.sleep(3)


async def example_custom_commands(device_address: str):
    """Use custom pypixelcolor commands."""
    async with WebSocketDisplayClient(device_address, verbose=True) as client:
        await client.send_text("Clearing in 3 seconds...")
        await asyncio.sleep(3)
        
        result = await client.session.execute_command(
            clear.clear
        )
        print(f"Clear result: {result}")
        
        await asyncio.sleep(2)
        
        await client.send_text("Display cleared!")


async def example_colored_text(device_address: str):
    """Send text with different colors."""
    async with WebSocketDisplayClient(device_address, verbose=True) as client:
        colors = [
            ("ff0000", "Red"),
            ("00ff00", "Green"),
            ("0000ff", "Blue"),
            ("ffff00", "Yellow"),
            ("ff00ff", "Magenta"),
            ("00ffff", "Cyan"),
            ("ffffff", "White"),
        ]
        
        for color_hex, color_name in colors:
            print(f"Color: {color_name}")
            await client.send_text(
                text=color_name,
                animation=0,
                speed=100,
                color=color_hex
            )
            await asyncio.sleep(2)


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python api_usage.py <device-address>")
        print("\nAvailable examples:")
        print("  - example_basic_text")
        print("  - example_brightness_control")
        print("  - example_animations")
        print("  - example_custom_commands")
        print("  - example_colored_text")
        sys.exit(1)
    
    device_address = sys.argv[1]
    
    print("Running all examples...")
    print("=" * 50)
    
    asyncio.run(example_basic_text(device_address))
    asyncio.run(example_colored_text(device_address))
    asyncio.run(example_animations(device_address))
    asyncio.run(example_brightness_control(device_address))
    asyncio.run(example_custom_commands(device_address))
    
    print("\n" + "=" * 50)
    print("All examples completed!")
