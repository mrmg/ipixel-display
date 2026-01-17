#!/usr/bin/env python3
"""Debug script to test ASCII display rendering."""

import sys
import time


def test_ansi_colors():
    """Test basic ANSI color rendering."""
    print("Testing ANSI Color Support")
    print("=" * 64)
    print()
    
    # Test 1: Simple colored blocks
    print("Test 1: Basic colored blocks")
    print("Red:   ", end="")
    sys.stdout.write('\033[48;2;255;0;0m  \033[0m')
    print()
    
    print("Green: ", end="")
    sys.stdout.write('\033[48;2;0;255;0m  \033[0m')
    print()
    
    print("Blue:  ", end="")
    sys.stdout.write('\033[48;2;0;0;255m  \033[0m')
    print()
    print()
    
    # Test 2: Full line of colored blocks
    print("Test 2: Full line (should be 64 chars wide)")
    for i in range(64):
        r = int((i / 64) * 255)
        sys.stdout.write(f'\033[48;2;{r};0;0m ')
    sys.stdout.write('\033[0m\n')
    print()
    
    # Test 3: Check cursor positioning
    print("Test 3: Clear screen and cursor positioning")
    time.sleep(1)
    
    # Clear screen and move to home
    sys.stdout.write('\033[2J\033[H')
    sys.stdout.flush()
    
    # Draw a simple pattern
    print("After clear - Drawing 5x5 grid:")
    for y in range(5):
        for x in range(64):
            if x < 5:
                # White blocks
                sys.stdout.write('\033[48;2;255;255;255m ')
            else:
                # Black blocks
                sys.stdout.write('\033[48;2;0;0;0m ')
        sys.stdout.write('\033[0m\n')
    
    # Reserved line
    print("Reserved line for logging")
    sys.stdout.flush()
    
    print()
    print("Test complete!")


def test_ascii_display_directly():
    """Test the AsciiDisplayAdapter directly."""
    print("\n\nTesting AsciiDisplayAdapter directly")
    print("=" * 64)
    print()
    
    try:
        from src.ipixel_display.ascii_display import AsciiDisplayAdapter
        
        adapter = AsciiDisplayAdapter(enabled=True, mirror_mode=False)
        
        print("Created adapter, clearing screen...")
        adapter.clear_screen()
        
        print("Drawing test pattern...")
        # Draw a test pattern
        for y in range(19):
            for x in range(64):
                if y < 5 and x < 10:
                    # Red box top-left
                    adapter.set_pixel(x, y, (255, 0, 0))
                elif y >= 14 and x >= 54:
                    # Green box bottom-right
                    adapter.set_pixel(x, y, (0, 255, 0))
                else:
                    # Black background
                    adapter.set_pixel(x, y, (0, 0, 0))
        
        adapter.set_log_message("Test pattern - Red top-left, Green bottom-right")
        
        print("Rendering...")
        adapter.render()
        
        time.sleep(3)
        
        print("\n\nTest pattern should be visible above")
        
    except Exception as e:
        print(f"Error testing adapter: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    print("ASCII Display Debug Tests")
    print("=" * 64)
    print()
    
    # Check terminal capabilities
    print(f"TERM: {sys.stdout.isatty()}")
    print(f"Terminal type: {sys.stdout}")
    print()
    
    try:
        test_ansi_colors()
        test_ascii_display_directly()
    except KeyboardInterrupt:
        print("\n\nInterrupted by user")
