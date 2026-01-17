#!/usr/bin/env python3
"""Test get_status_info logic inline."""

from typing import Dict, Optional

def get_status_info(status: str, etd: str, dep: Optional[Dict] = None) -> tuple:
    """Get status display info.
    
    Returns: (color_name, status_text)
    - Cancelled: "CN" in red
    - Delayed: delay minutes (e.g. "5") in red  
    - On time: "OK" in green
    """
    # Check if we have the departure dict with structured data
    if dep:
        if dep.get("is_cancelled"):
            return "red", "CN"
        
        delay_mins = dep.get("delay_minutes", 0)
        if delay_mins > 0:
            # Show delay in minutes (2 digits max)
            delay_str = str(min(delay_mins, 99))
            return "red", delay_str
    
    # Fallback to string parsing
    status_lower = status.lower() if status else ""

    if "cancelled" in status_lower or "canceled" in status_lower:
        return "red", "CN"

    if "delayed" in status_lower or "exp:" in status_lower or (etd and etd != "On time"):
        # Try to extract delay minutes from status or etd
        # If we can't determine, show "??"
        return "red", "??"

    return "green", "OK"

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
print("\nAll tests passed!" if all(
    get_status_info(s, e, d) == exp 
    for s, e, d, exp in test_cases
) else "\nSome tests failed!")
