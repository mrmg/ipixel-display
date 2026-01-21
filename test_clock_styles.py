#!/usr/bin/env python3
"""Test script for clock styles - renders each style and saves preview images."""

import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from ipixel_display.clock_styles import ALL_STYLES
from datetime import datetime

def test_all_styles():
    """Test that all clock styles render without errors."""
    print("Testing all clock styles...")
    print(f"Found {len(ALL_STYLES)} styles\n")

    # Create output directory for previews
    preview_dir = os.path.join(os.path.dirname(__file__), 'clock_previews')
    os.makedirs(preview_dir, exist_ok=True)

    # Get current time for testing
    now = datetime.now()
    hour, minute, second = now.hour, now.minute, now.second

    # Also test with a specific time to show digit variety
    test_times = [
        (now.hour, now.minute, now.second),
        (12, 34, 56),
        (23, 59, 0),
        (0, 0, 0),
    ]

    all_passed = True

    for style_class in ALL_STYLES:
        style_name = style_class.__name__
        print(f"Testing {style_name}...", end=" ")

        try:
            style = style_class()

            # Test multiple renders (important for animated styles)
            for i, (h, m, s) in enumerate(test_times):
                img = style.render(h, m, s)

                # Verify image properties
                assert img.size == (64, 20), f"Wrong size: {img.size}"
                assert img.mode == 'RGB', f"Wrong mode: {img.mode}"

                # Save first render as preview
                if i == 0:
                    preview_path = os.path.join(preview_dir, f"{style_name.lower()}.png")
                    img.save(preview_path)

            # Test multiple frames for animated styles
            for _ in range(5):
                img = style.render(hour, minute, second)

            print(f"OK (update_interval={style.update_interval}s)")

        except Exception as e:
            print(f"FAILED: {e}")
            all_passed = False
            import traceback
            traceback.print_exc()

    print(f"\nPreviews saved to: {preview_dir}/")

    if all_passed:
        print("\n All clock styles passed!")
        return 0
    else:
        print("\n Some styles failed!")
        return 1


if __name__ == "__main__":
    sys.exit(test_all_styles())
