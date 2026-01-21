"""
ipixel-output: Generic text display tool for Yeezer LED signs

Display arbitrary text with ANSI-style color tags on Yeezer LED signs.
Supports automatic scrolling for long text and JSON input format.
"""

__version__ = "0.1.0"

from .display import display_text, display_rows

__all__ = ["display_text", "display_rows", "__version__"]
