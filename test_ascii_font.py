#!/usr/bin/env python3
"""Test ASCII text rendering with numbers."""

import asyncio
from src.ipixel_display.ascii_display import AsciiDisplayAdapter

async def test_text_rendering():
    adapter = AsciiDisplayAdapter(enabled=True, mirror_mode=False)
    
    adapter.clear_screen()
    adapter.clear((0, 0, 0))
    
    # Test 1: Letters
    print("Test 1: Rendering letters...")
    adapter.render_text("HELLO WORLD", x=2, y=2, color=(0, 255, 0))
    adapter.set_log_message("Test 1: Letters")
    adapter.render()
    await asyncio.sleep(2)
    
    # Test 2: Numbers
    print("Test 2: Rendering numbers...")
    adapter.clear((0, 0, 0))
    adapter.render_text("0123456789", x=2, y=7, color=(255, 0, 0))
    adapter.set_log_message("Test 2: Numbers")
    adapter.render()
    await asyncio.sleep(2)
    
    # Test 3: Mixed
    print("Test 3: Rendering mixed...")
    adapter.clear((0, 0, 0))
    adapter.render_text("VERSION 1.2.3", x=2, y=7, color=(0, 255, 255))
    adapter.set_log_message("Test 3: Mixed text and numbers")
    adapter.render()
    await asyncio.sleep(2)
    
    # Test 4: Special chars
    print("Test 4: Rendering special chars...")
    adapter.clear((0, 0, 0))
    adapter.render_text("LOADING...", x=2, y=7, color=(255, 255, 0))
    adapter.set_log_message("Test 4: Special characters")
    adapter.render()
    await asyncio.sleep(2)
    
    print("\nDone!")

if __name__ == "__main__":
    asyncio.run(test_text_rendering())
