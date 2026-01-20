"""Matrix rain clock style - falling green characters like The Matrix."""

import random
import string
from PIL import Image
from .base import ClockStyle, WIDTH, HEIGHT, BLACK


class MatrixColumn:
    """A single column of falling characters."""

    # Characters to use (katakana-like feel with available chars)
    CHARS = string.ascii_uppercase + string.digits + "/<>\\-!?"

    def __init__(self, x: int):
        self.x = x
        self.reset()

    def reset(self):
        """Reset column to start falling again."""
        self.y = random.randint(-HEIGHT, 0)
        self.speed = random.uniform(0.3, 0.8)
        self.length = random.randint(3, 8)
        self.chars = [random.choice(self.CHARS) for _ in range(self.length)]

    def update(self):
        """Move the column down."""
        self.y += self.speed
        # Randomly change characters for that "digital" effect
        if random.random() < 0.1:
            idx = random.randint(0, len(self.chars) - 1)
            self.chars[idx] = random.choice(self.CHARS)

        if self.y > HEIGHT + self.length:
            self.reset()


class MatrixClock(ClockStyle):
    """Displays time with Matrix-style falling characters."""

    # Number of columns (spread across width)
    NUM_COLUMNS = 12

    # Colors
    BRIGHT_GREEN = (150, 255, 150)
    MED_GREEN = (0, 180, 0)
    DIM_GREEN = (0, 80, 0)
    TIME_COLOR = (200, 255, 200)

    def __init__(self):
        super().__init__()
        # Create columns evenly spaced
        spacing = WIDTH // self.NUM_COLUMNS
        self.columns = [
            MatrixColumn(i * spacing + random.randint(0, spacing // 2))
            for i in range(self.NUM_COLUMNS)
        ]

    @property
    def name(self) -> str:
        return "Matrix"

    @property
    def update_interval(self) -> float:
        return 0.1

    def _draw_char_simple(self, pixels, x: int, y: int, brightness: int):
        """Draw a simplified character representation (single bright pixel)."""
        if 0 <= x < WIDTH and 0 <= y < HEIGHT:
            # Vary the green intensity
            g = min(255, brightness)
            pixels[x, y] = (g // 4, g, g // 4)

    def render(self, hour: int, minute: int, second: int) -> Image.Image:
        img = self.create_base_image(BLACK)
        pixels = img.load()

        # Update and draw matrix columns
        for col in self.columns:
            col.update()

            # Draw the falling characters (as pixels with varying brightness)
            for i in range(col.length):
                char_y = int(col.y) - i
                if 0 <= char_y < HEIGHT:
                    # Head is brightest, fades toward tail
                    if i == 0:
                        brightness = 255
                    else:
                        brightness = max(40, 200 - i * 30)
                    self._draw_char_simple(pixels, col.x, char_y, brightness)

        # Draw time centered
        time_str = f"{hour:02d}:{minute:02d}"
        time_width = self.get_text_width(time_str)
        time_x = (WIDTH - time_width) // 2
        time_y = (HEIGHT - 5) // 2

        # Draw background box for readability
        for y in range(time_y - 1, time_y + 6):
            for x in range(time_x - 2, time_x + time_width + 2):
                if 0 <= x < WIDTH and 0 <= y < HEIGHT:
                    pixels[x, y] = (0, 20, 0)  # Very dark green

        self.render_text(img, time_str, time_x, time_y, self.TIME_COLOR)

        return img
