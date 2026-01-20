"""Base class for clock style renderers."""

from abc import ABC, abstractmethod
from PIL import Image
from pathlib import Path

# Display dimensions
WIDTH = 64
HEIGHT = 20

# Font configuration
CHAR_WIDTH = 3
CHAR_HEIGHT = 5
CHAR_SPACING = 1

# Common colors
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
CYAN = (0, 150, 255)


class ClockStyle(ABC):
    """Abstract base class for clock style renderers."""

    WIDTH = 64
    HEIGHT = 20

    def __init__(self):
        self._font_map = None

    @property
    def font_map(self) -> dict:
        """Lazy-load font map when needed."""
        if self._font_map is None:
            self._font_map = self._load_font_map()
        return self._font_map

    def _load_font_map(self) -> dict:
        """Load the bitmap font from font_spritesheet.png."""
        current_dir = Path(__file__).parent.parent
        spritesheet_path = current_dir / "font_spritesheet.png"

        if not spritesheet_path.exists():
            raise FileNotFoundError(f"Font spritesheet not found at {spritesheet_path}")

        img = Image.open(spritesheet_path)
        pixels = img.load()

        font_map = {}
        chars_row1 = "1234567890ABCDEFGHIJK</%"
        chars_row2 = "LMNOPQRSTUVWXYZ:,.!?&>\\-"

        all_chars = [(chars_row1, 0), (chars_row2, 5)]

        for chars, start_y in all_chars:
            for i, char in enumerate(chars):
                bitmap = []
                x_offset = i * CHAR_WIDTH

                for y in range(CHAR_HEIGHT):
                    row = []
                    for x in range(CHAR_WIDTH):
                        try:
                            px = pixels[x_offset + x, start_y + y]
                            if isinstance(px, int):
                                is_on = px > 0
                            elif isinstance(px, (tuple, list)):
                                is_on = px[0] > 0 or px[1] > 0 or px[2] > 0
                            else:
                                is_on = False
                        except IndexError:
                            is_on = False
                        row.append(1 if is_on else 0)
                    bitmap.append(row)

                font_map[char] = bitmap

        font_map[' '] = [[0, 0, 0] for _ in range(CHAR_HEIGHT)]
        return font_map

    def get_text_width(self, text: str) -> int:
        """Calculate the pixel width of text when rendered."""
        if not text:
            return 0

        text_upper = text.upper()
        total_width = 0

        for i, char in enumerate(text_upper):
            if char not in self.font_map:
                char = '?'
            bitmap = self.font_map[char]
            char_width = len(bitmap[0]) if bitmap else CHAR_WIDTH
            total_width += char_width
            if i < len(text_upper) - 1:
                next_char = text_upper[i + 1]
                if char not in {':', ' '} and next_char not in {':', ' '}:
                    total_width += CHAR_SPACING

        return total_width

    def render_text(self, img: Image.Image, text: str, x: int, y: int, color: tuple) -> int:
        """Render text onto a PIL Image using the bitmap font.

        Returns:
            Final x position after rendering
        """
        pixels = img.load()
        current_x = x
        text_upper = text.upper()

        for i, char in enumerate(text_upper):
            if char not in self.font_map:
                char = '?'

            bitmap = self.font_map[char]
            char_width = len(bitmap[0]) if bitmap else CHAR_WIDTH

            if current_x > img.width:
                break

            for row_idx, row in enumerate(bitmap):
                for col_idx, pixel in enumerate(row):
                    if pixel:
                        px = current_x + col_idx
                        py = y + row_idx
                        if 0 <= px < img.width and 0 <= py < img.height:
                            pixels[px, py] = color

            if i < len(text_upper) - 1:
                next_char = text_upper[i + 1]
                if char not in {':', ' '} and next_char not in {':', ' '}:
                    current_x += CHAR_SPACING
            current_x += char_width

        return current_x

    def render_text_alpha(self, img: Image.Image, text: str, x: int, y: int, color: tuple, alpha: float) -> int:
        """Render text with alpha blending (for fade effects).

        Args:
            alpha: 0.0 = fully transparent, 1.0 = fully opaque
        """
        pixels = img.load()
        current_x = x
        text_upper = text.upper()

        for i, char in enumerate(text_upper):
            if char not in self.font_map:
                char = '?'

            bitmap = self.font_map[char]
            char_width = len(bitmap[0]) if bitmap else CHAR_WIDTH

            if current_x > img.width:
                break

            for row_idx, row in enumerate(bitmap):
                for col_idx, pixel in enumerate(row):
                    if pixel:
                        px = current_x + col_idx
                        py = y + row_idx
                        if 0 <= px < img.width and 0 <= py < img.height:
                            # Blend with existing pixel
                            existing = pixels[px, py]
                            blended = tuple(
                                int(existing[c] * (1 - alpha) + color[c] * alpha)
                                for c in range(3)
                            )
                            pixels[px, py] = blended

            if i < len(text_upper) - 1:
                next_char = text_upper[i + 1]
                if char not in {':', ' '} and next_char not in {':', ' '}:
                    current_x += CHAR_SPACING
            current_x += char_width

        return current_x

    def create_base_image(self, bg_color: tuple = BLACK) -> Image.Image:
        """Create a new blank image with the given background color."""
        return Image.new('RGB', (self.WIDTH, self.HEIGHT), color=bg_color)

    @abstractmethod
    def render(self, hour: int, minute: int, second: int) -> Image.Image:
        """Render the clock face for the given time.

        Args:
            hour: Hour (0-23)
            minute: Minute (0-59)
            second: Second (0-59)

        Returns:
            PIL Image with the rendered clock
        """
        pass

    @property
    @abstractmethod
    def name(self) -> str:
        """Style name for logging."""
        pass

    @property
    def update_interval(self) -> float:
        """How often to refresh (seconds). Override for animations."""
        return 0.5
