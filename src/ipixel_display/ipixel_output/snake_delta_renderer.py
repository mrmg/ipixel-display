"""
Delta pixel renderer for snake game.
Only sends changed pixels instead of full images.
"""

from PIL import Image
from typing import Dict, List, Tuple, Optional


def compare_images(old_img: Optional[Image.Image], new_img: Image.Image) -> List[Tuple[int, int, Tuple[int, int, int]]]:
    """
    Compare two images and return list of changed pixels.
    
    Returns:
        List of (x, y, (r, g, b)) tuples for pixels that changed
    """
    changed_pixels = []
    
    if old_img is None:
        # First frame - all pixels are "changed"
        for x in range(new_img.width):
            for y in range(new_img.height):
                pixel = new_img.getpixel((x, y))
                if isinstance(pixel, tuple):
                    r, g, b = pixel[0], pixel[1], pixel[2]
                else:
                    r, g, b = pixel, pixel, pixel
                changed_pixels.append((x, y, (r, g, b)))
    else:
        # Compare pixels
        for x in range(new_img.width):
            for y in range(new_img.height):
                new_pixel = new_img.getpixel((x, y))
                old_pixel = old_img.getpixel((x, y))
                
                if new_pixel != old_pixel:
                    if isinstance(new_pixel, tuple):
                        r, g, b = new_pixel[0], new_pixel[1], new_pixel[2]
                    else:
                        r, g, b = new_pixel, new_pixel, new_pixel
                    changed_pixels.append((x, y, (r, g, b)))
    
    return changed_pixels


def build_pixel_update_commands(pixels: List[Tuple[int, int, Tuple[int, int, int]]]) -> List[bytes]:
    """
    Build individual pixel set commands.
    
    Command format (hypothetical - device may vary):
    - Length: 8 bytes (minimal command)
    - Reserved: 0
    - Command ID: 0x08 (pixel set - guessing based on pattern)
    - Type ID: 0x00
    - X: pixel x coordinate
    - Y: pixel y coordinate
    - R: red value
    - G: green value
    - B: blue value
    
    But let's keep it simpler - use command ID that might work
    """
    commands = []
    
    for x, y, (r, g, b) in pixels:
        # Try command structure: set individual pixel
        # Format: [length=7, reserved=0, cmd_id=0x09, type=0x00, x, y, color_byte]
        # Or we could pack RGB into fewer bytes
        
        # Simplified: send as a compact command
        # Byte 0: Length (7 bytes)
        # Byte 1: Reserved (0)
        # Byte 2: Command ID (0x09 for pixel - guessing)
        # Byte 3: Type (0x00)
        # Bytes 4-5: X, Y coordinates
        # Bytes 6-8: R, G, B
        
        cmd = bytes([
            8,      # Command length
            0,      # Reserved
            0x09,   # Hypothetical pixel command ID
            0x00,   # Type
            x & 0xFF,
            y & 0xFF,
            r & 0xFF,
            g & 0xFF,
            b & 0xFF
        ])
        commands.append(cmd)
    
    return commands


def estimate_bandwidth(pixels: List[Tuple[int, int, Tuple[int, int, int]]]) -> Dict[str, int]:
    """Estimate bandwidth usage for delta pixel approach."""
    num_pixels = len(pixels)
    bytes_per_pixel = 9  # 9-byte command per pixel
    total_bytes = num_pixels * bytes_per_pixel
    
    # Accounting for BLE chunks (20 bytes per chunk)
    chunks_needed = (total_bytes + 19) // 20
    
    return {
        'num_pixels': num_pixels,
        'bytes_per_pixel': bytes_per_pixel,
        'total_bytes': total_bytes,
        'ble_chunks': chunks_needed,
        'estimated_ms': chunks_needed * 1.5,  # 1ms per chunk + overhead
    }
