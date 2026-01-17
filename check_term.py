#!/usr/bin/env python3
"""Simple terminal capability test."""

import sys
import os

print("Terminal Capability Test")
print("=" * 50)
print()
print(f"sys.stdout.isatty(): {sys.stdout.isatty()}")
print(f"sys.stderr.isatty(): {sys.stderr.isatty()}")
print(f"TERM env var: {os.getenv('TERM', 'NOT SET')}")
print(f"COLORTERM env var: {os.getenv('COLORTERM', 'NOT SET')}")
print()

if sys.stdout.isatty():
    print("✓ Running in a TTY - colors should work!")
    print()
    print("Color test:")
    sys.stdout.write("Red background: \033[48;2;255;0;0m  \033[0m\n")
    sys.stdout.write("Green background: \033[48;2;0;255;0m  \033[0m\n")
    sys.stdout.write("Blue background: \033[48;2;0;0;255m  \033[0m\n")
else:
    print("✗ NOT running in a TTY - colors may not work")
    print("  Try running this script directly in a terminal")
    print("  Or set FORCE_COLOR=1 environment variable")
