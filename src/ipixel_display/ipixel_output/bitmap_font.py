"""
Bitmap font rendering utilities.
Handles loading font spritesheets and rendering text to PIL images.
"""

from PIL import Image
import pkg_resources
import os

CHAR_WIDTH = 3
CHAR_HEIGHT = 5
CHAR_SPACING = 1

from typing import Optional

def load_font_from_spritesheet(spritesheet_path: Optional[str] = None) -> dict:
    """
    Load font map from spritesheet.
    If path is not provided, tries to load 'font_spritesheet.png' from package resources.
    """
    if spritesheet_path is None:
        try:
            if os.path.exists("font_spritesheet.png"):
                spritesheet_path = "font_spritesheet.png"
            else:
                import importlib.resources
                current_dir = os.path.dirname(os.path.abspath(__file__))
                potential_path = os.path.join(current_dir, "font_spritesheet.png")
                if os.path.exists(potential_path):
                    spritesheet_path = potential_path
        except Exception:
            pass

    current_dir = os.path.dirname(os.path.abspath(__file__))
    fallback_path = os.path.join(current_dir, "font_spritesheet.png")

    if not spritesheet_path or not os.path.exists(spritesheet_path):
        if os.path.exists(fallback_path):
            spritesheet_path = fallback_path
        else:
            raise FileNotFoundError(f"Font spritesheet not found. Looked at {spritesheet_path} and {fallback_path}")

    print(f"Debug: Loading font from: {spritesheet_path}", file=__import__("sys").stderr)

    img = Image.open(spritesheet_path)
    pixels = img.load()
    if pixels is None:
        raise ValueError("Failed to load image pixels")
    
    font_map = {}
    
    chars_row1 = "1234567890ABCDEFGHIJK"
    chars_row2 = "LMNOPQRSTUVWXYZ:,.!?&"
    
    all_chars = [
        (chars_row1, 0),
        (chars_row2, 5)
    ]
    
    for chars, start_y in all_chars:
        for i, char in enumerate(chars):
            bitmap = []
            x_offset = i * CHAR_WIDTH
            
            for y in range(CHAR_HEIGHT):
                row = []
                for x in range(CHAR_WIDTH):
                    try:
                        # type: ignore
                        px = pixels[x_offset + x, start_y + y] 
                        if isinstance(px, int):
                            is_on = px > 0
                        elif isinstance(px, tuple) or isinstance(px, list):
                            is_on = px[0] > 0 or px[1] > 0 or px[2] > 0
                        else:
                            is_on = False
                    except IndexError:
                        is_on = False
                    row.append(1 if is_on else 0)
                bitmap.append(row)
            
            font_map[char] = bitmap
    
    font_map[' '] = [[0, 0] for _ in range(CHAR_HEIGHT)]
    
    return font_map


NO_SPACING_BEFORE = {':', ' '}
NO_SPACING_AFTER = {':'}

def get_text_width(text: str, font_map: dict) -> int:
    if len(text) == 0:
        return 0
    
    text_upper = text.upper()
    total_width = 0
    for i, char in enumerate(text_upper):
        if char not in font_map:
            char = '?'
        bitmap = font_map[char]
        char_width = len(bitmap[0]) if bitmap else CHAR_WIDTH
        total_width += char_width
        if i < len(text_upper) - 1:
            next_char = text_upper[i + 1]
            if char not in NO_SPACING_AFTER and next_char not in NO_SPACING_BEFORE:
                total_width += CHAR_SPACING
    
    return total_width


def render_text(img: Image.Image, text: str, x: int, y: int, color: tuple, font_map: dict) -> int:
    pixels = img.load()
    if pixels is None:
        return x
    
    current_x = x
    text_upper = text.upper()
    
    for i, char in enumerate(text_upper):
        if char not in font_map:
            char = '?'
        
        bitmap = font_map[char]
        char_width = len(bitmap[0]) if bitmap else CHAR_WIDTH
        
        if current_x > img.width:
            break
            
        if current_x + char_width < 0:
            spacing = 0
            if i < len(text_upper) - 1:
                next_char = text_upper[i + 1]
                if char not in NO_SPACING_AFTER and next_char not in NO_SPACING_BEFORE:
                    spacing = CHAR_SPACING
            current_x += char_width + spacing
            continue
            
        for row_idx, row in enumerate(bitmap):
            for col_idx, pixel in enumerate(row):
                if pixel:
                    px = current_x + col_idx
                    py = y + row_idx
                    if 0 <= px < img.width and 0 <= py < img.height:
                        pixels[px, py] = color
        
        spacing = 0
        if i < len(text_upper) - 1:
            next_char = text_upper[i + 1]
            if char not in NO_SPACING_AFTER and next_char not in NO_SPACING_BEFORE:
                spacing = CHAR_SPACING
        current_x += char_width + spacing
    
    return current_x
