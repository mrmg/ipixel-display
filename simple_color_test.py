#!/usr/bin/env python3
"""Simple test to verify ANSI color rendering."""

import sys

print("Simple ANSI Color Test")
print("=" * 64)
print()

# Test that should show red blocks
print("These should be RED blocks:")
sys.stdout.write('\033[38;2;255;0;0m')
sys.stdout.write('█' * 10)
sys.stdout.write('\033[0m')
print()
print()

# Test green
print("These should be GREEN blocks:")
sys.stdout.write('\033[38;2;0;255;0m')
sys.stdout.write('█' * 10)
sys.stdout.write('\033[0m')
print()
print()

# Test blue
print("These should be BLUE blocks:")
sys.stdout.write('\033[38;2;0;0;255m')
sys.stdout.write('█' * 10)
sys.stdout.write('\033[0m')
print()
print()

# Test gradient
print("This should be a RED gradient:")
for i in range(64):
    r = int((i / 63) * 255)
    sys.stdout.write(f'\033[38;2;{r};0;0m█\033[0m')
print()
print()

print("If you see colors above, your terminal supports ANSI colors!")
print("If you only see black blocks, colors are being stripped.")
