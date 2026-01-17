#!/usr/bin/env python3
"""Detailed ANSI escape code test."""

import sys
import time

print("Detailed ANSI Escape Code Test")
print("=" * 64)
print()

# Test 1: Basic escape codes
print("Test 1: Basic text formatting")
print("Normal text")
print("\033[1mBold text\033[0m")
print("\033[4mUnderlined text\033[0m")
print()

# Test 2: Foreground colors
print("Test 2: Foreground colors (text color)")
print("\033[31mRed text\033[0m")
print("\033[32mGreen text\033[0m")
print("\033[34mBlue text\033[0m")
print()

# Test 3: Background colors (8-bit)
print("Test 3: Background colors (8-bit)")
print("\033[41m Red background \033[0m")
print("\033[42m Green background \033[0m")
print("\033[44m Blue background \033[0m")
print()

# Test 4: 24-bit RGB background colors (what we need)
print("Test 4: 24-bit RGB background colors")
print("Testing with spaces:")
sys.stdout.write("\033[48;2;255;0;0m    \033[0m <- Should be red\n")
sys.stdout.write("\033[48;2;0;255;0m    \033[0m <- Should be green\n")
sys.stdout.write("\033[48;2;0;0;255m    \033[0m <- Should be blue\n")
sys.stdout.write("\033[48;2;255;255;0m    \033[0m <- Should be yellow\n")
sys.stdout.flush()
print()

# Test 5: Full blocks vs spaces
print("Test 5: Full block characters vs spaces")
print("Using spaces with background:")
sys.stdout.write("\033[48;2;255;0;0m          \033[0m\n")
print("Using full block unicode character █:")
sys.stdout.write("\033[38;2;255;0;0m██████████\033[0m\n")
sys.stdout.flush()
print()

# Test 6: Gradient using 24-bit color
print("Test 6: Red gradient (0-255)")
for i in range(16):
    r = int((i / 15) * 255)
    sys.stdout.write(f"\033[48;2;{r};0;0m  \033[0m")
sys.stdout.write("\n")
sys.stdout.flush()
print()

# Test 7: Clear and reposition
print("Test 7: Clear screen and cursor positioning")
print("Clearing screen in 2 seconds...")
time.sleep(2)

sys.stdout.write("\033[2J")  # Clear screen
sys.stdout.write("\033[H")   # Move to home
sys.stdout.flush()

print("Screen cleared! Drawing a simple pattern:")
print()

# Draw a simple colored grid
for y in range(10):
    for x in range(32):
        r = int((x / 32) * 255)
        g = int((y / 10) * 255)
        b = 128
        sys.stdout.write(f"\033[48;2;{r};{g};{b}m  \033[0m")
    sys.stdout.write("\n")

sys.stdout.flush()
print()
print("Test complete!")
