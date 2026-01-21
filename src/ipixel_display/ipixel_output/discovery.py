"""
Bluetooth device discovery for Yeezer/iPixel LED signs.
"""

import asyncio
from typing import List, Tuple, Optional
from bleak import BleakScanner
from bleak.backends.device import BLEDevice
from bleak.backends.scanner import AdvertisementData

# Keywords to identify potential devices
TARGET_KEYWORDS = ['ipixel', 'yeezer', 'led', 'sign', 'display', 'light']

async def find_devices(timeout: float = 5.0) -> List[Tuple[BLEDevice, AdvertisementData]]:
    """
    Scan for BLE devices and filter for potential LED signs.
    """
    print(f"Scanning for devices (timeout={timeout}s)...")
    
    try:
        devices = await BleakScanner.discover(timeout=timeout, return_adv=True)
        
        candidates = []
        for address, (device, adv_data) in devices.items():
            name = (device.name or "").lower()
            if any(k in name for k in TARGET_KEYWORDS):
                candidates.append((device, adv_data))
                
        return candidates
        
    except Exception as e:
        print(f"Error scanning: {e}")
        return []

def select_device(devices: List[Tuple[BLEDevice, AdvertisementData]]) -> Optional[str]:
    """
    Interactive device selection.
    Returns selected address or None.
    """
    if not devices:
        print("No compatible devices found.")
        return None
        
    print(f"\nFound {len(devices)} potential devices:")
    
    for i, (device, adv) in enumerate(devices, 1):
        name = device.name or "Unknown"
        rssi = adv.rssi
        print(f"{i}. {name} ({device.address}) [RSSI: {rssi}]")
        
    if len(devices) == 1:
        print(f"\nAuto-selecting sole device: {devices[0][0].name}")
        return devices[0][0].address
        
    while True:
        try:
            choice = input("\nSelect device (number): ")
            idx = int(choice) - 1
            if 0 <= idx < len(devices):
                return devices[idx][0].address
            print("Invalid selection.")
        except ValueError:
            print("Please enter a number.")
        except (KeyboardInterrupt, EOFError):
            return None
