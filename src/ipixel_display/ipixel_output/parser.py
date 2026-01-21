"""
Parser for ANSI-style color tags in text.
Supports [color]text[/color] syntax.
"""

import re
from typing import List, Tuple, Dict

# Color definitions
COLORS = {
    'red': (255, 0, 0),
    'green': (0, 255, 0),
    'blue': (0, 0, 255),
    'yellow': (255, 255, 0),
    'cyan': (0, 255, 255),
    'magenta': (255, 0, 255),
    'white': (255, 255, 255),
    'black': (0, 0, 0),
    'amber': (255, 165, 0),
    'orange': (255, 140, 0),
    'purple': (128, 0, 128),
    'pink': (255, 192, 203),
}

# Regex for finding tags: [color] or [/color] or [/] or [#RRGGBB]
TAG_PATTERN = re.compile(r'\[(/?)([a-zA-Z]*|#[0-9a-fA-F]{6})\]')


def parse_colored_text(text: str, default_color: tuple = (255, 255, 255)) -> List[Tuple[str, tuple]]:
    """
    Parse text with color tags into segments.
    
    Args:
        text: Input text with tags like "Hello [red]World[/red]"
        default_color: Base color for text
        
    Returns:
        List of (text_segment, color_tuple)
        
    Example:
        >>> parse_colored_text("A [red]B[/red] C", white)
        [('A ', white), ('B', red), (' C', white)]
    """
    if not text:
        return []
        
    segments = []
    color_stack = [default_color]
    current_pos = 0
    
    for match in TAG_PATTERN.finditer(text):
        # Add text before the tag
        pre_text = text[current_pos:match.start()]
        if pre_text:
            segments.append((pre_text, color_stack[-1]))
            
        is_closing = match.group(1) == '/'
        tag_content = match.group(2).lower()
        
        if is_closing:
            # Pop from stack if possible, but keep default color
            if len(color_stack) > 1:
                color_stack.pop()
        else:
            # Parse new color
            new_color = None
            
            # Check for hex color
            if tag_content.startswith('#'):
                try:
                    r = int(tag_content[1:3], 16)
                    g = int(tag_content[3:5], 16)
                    b = int(tag_content[5:7], 16)
                    new_color = (r, g, b)
                except ValueError:
                    pass
            
            # Check for named color
            elif tag_content in COLORS:
                new_color = COLORS[tag_content]
            
            # Push to stack if valid
            if new_color:
                color_stack.append(new_color)
            else:
                # Treat invalid tag as literal text? Or ignore?
                # For now, let's treat it as a tag but with no color change (duplicate current)
                # Actually better to just ignore invalid tags
                pass
                
        current_pos = match.end()
        
    # Add remaining text
    remaining = text[current_pos:]
    if remaining:
        segments.append((remaining, color_stack[-1]))
        
    return segments


def strip_tags(text: str) -> str:
    """Remove all color tags from text."""
    return TAG_PATTERN.sub('', text)
