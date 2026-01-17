#!/usr/bin/env python3
"""Test train status display logic."""

from src.ipixel_display.trains_app import get_status_info

# Test cases
test_cases = [
    # (status, etd, dep_dict, expected_result)
    ("On time", "On time", {"is_cancelled": False, "delay_minutes": 0}, ("green", "OK")),
    ("Delayed", "16:25", {"is_cancelled": False, "delay_minutes": 5}, ("red", "5")),
    ("Cancelled", "", {"is_cancelled": True, "delay_minutes": 0}, ("red", "CN")),
    ("Delayed", "16:35", {"is_cancelled": False, "delay_minutes": 15}, ("red", "15")),
    ("Delayed", "16:45", {"is_cancelled": False, "delay_minutes": 150}, ("red", "99")),  # Max 99
]

print("Testing train status display logic:")
print("=" * 60)

for status, etd, dep, expected in test_cases:
    result = get_status_info(status, etd, dep)
    status_str = f"Status: {status}, ETD: {etd}, Cancelled: {dep['is_cancelled']}, Delay: {dep['delay_minutes']}"
    print(f"\n{status_str}")
    print(f"  Expected: {expected}")
    print(f"  Got:      {result}")
    if result == expected:
        print(f"  ✓ PASS")
    else:
        print(f"  ✗ FAIL")

print("\n" + "=" * 60)
