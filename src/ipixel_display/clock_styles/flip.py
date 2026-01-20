"""Flip clock style - mechanical flip animation like vintage clocks."""

from PIL import Image
from .base import ClockStyle, WIDTH, HEIGHT, BLACK


class FlipClock(ClockStyle):
    """Displays time with mechanical flip-clock animation."""

    # Large digit bitmaps (7 wide x 11 tall)
    # These are custom-designed for the flip clock aesthetic
    LARGE_DIGITS = {
        '0': [
            [0,1,1,1,1,1,0],
            [1,1,0,0,0,1,1],
            [1,1,0,0,0,1,1],
            [1,1,0,0,0,1,1],
            [1,1,0,0,0,1,1],
            [1,1,0,0,0,1,1],
            [1,1,0,0,0,1,1],
            [1,1,0,0,0,1,1],
            [1,1,0,0,0,1,1],
            [1,1,0,0,0,1,1],
            [0,1,1,1,1,1,0],
        ],
        '1': [
            [0,0,0,1,1,0,0],
            [0,0,1,1,1,0,0],
            [0,1,1,1,1,0,0],
            [0,0,0,1,1,0,0],
            [0,0,0,1,1,0,0],
            [0,0,0,1,1,0,0],
            [0,0,0,1,1,0,0],
            [0,0,0,1,1,0,0],
            [0,0,0,1,1,0,0],
            [0,0,0,1,1,0,0],
            [0,1,1,1,1,1,0],
        ],
        '2': [
            [0,1,1,1,1,1,0],
            [1,1,0,0,0,1,1],
            [0,0,0,0,0,1,1],
            [0,0,0,0,0,1,1],
            [0,0,0,0,1,1,0],
            [0,0,0,1,1,0,0],
            [0,0,1,1,0,0,0],
            [0,1,1,0,0,0,0],
            [1,1,0,0,0,0,0],
            [1,1,0,0,0,0,0],
            [1,1,1,1,1,1,1],
        ],
        '3': [
            [0,1,1,1,1,1,0],
            [1,1,0,0,0,1,1],
            [0,0,0,0,0,1,1],
            [0,0,0,0,0,1,1],
            [0,0,0,0,1,1,0],
            [0,0,1,1,1,0,0],
            [0,0,0,0,1,1,0],
            [0,0,0,0,0,1,1],
            [0,0,0,0,0,1,1],
            [1,1,0,0,0,1,1],
            [0,1,1,1,1,1,0],
        ],
        '4': [
            [0,0,0,0,1,1,0],
            [0,0,0,1,1,1,0],
            [0,0,1,1,1,1,0],
            [0,1,1,0,1,1,0],
            [1,1,0,0,1,1,0],
            [1,1,1,1,1,1,1],
            [0,0,0,0,1,1,0],
            [0,0,0,0,1,1,0],
            [0,0,0,0,1,1,0],
            [0,0,0,0,1,1,0],
            [0,0,0,0,1,1,0],
        ],
        '5': [
            [1,1,1,1,1,1,1],
            [1,1,0,0,0,0,0],
            [1,1,0,0,0,0,0],
            [1,1,0,0,0,0,0],
            [1,1,1,1,1,1,0],
            [0,0,0,0,0,1,1],
            [0,0,0,0,0,1,1],
            [0,0,0,0,0,1,1],
            [0,0,0,0,0,1,1],
            [1,1,0,0,0,1,1],
            [0,1,1,1,1,1,0],
        ],
        '6': [
            [0,0,1,1,1,1,0],
            [0,1,1,0,0,0,0],
            [1,1,0,0,0,0,0],
            [1,1,0,0,0,0,0],
            [1,1,1,1,1,1,0],
            [1,1,0,0,0,1,1],
            [1,1,0,0,0,1,1],
            [1,1,0,0,0,1,1],
            [1,1,0,0,0,1,1],
            [1,1,0,0,0,1,1],
            [0,1,1,1,1,1,0],
        ],
        '7': [
            [1,1,1,1,1,1,1],
            [0,0,0,0,0,1,1],
            [0,0,0,0,0,1,1],
            [0,0,0,0,1,1,0],
            [0,0,0,0,1,1,0],
            [0,0,0,1,1,0,0],
            [0,0,0,1,1,0,0],
            [0,0,1,1,0,0,0],
            [0,0,1,1,0,0,0],
            [0,0,1,1,0,0,0],
            [0,0,1,1,0,0,0],
        ],
        '8': [
            [0,1,1,1,1,1,0],
            [1,1,0,0,0,1,1],
            [1,1,0,0,0,1,1],
            [1,1,0,0,0,1,1],
            [0,1,1,1,1,1,0],
            [1,1,0,0,0,1,1],
            [1,1,0,0,0,1,1],
            [1,1,0,0,0,1,1],
            [1,1,0,0,0,1,1],
            [1,1,0,0,0,1,1],
            [0,1,1,1,1,1,0],
        ],
        '9': [
            [0,1,1,1,1,1,0],
            [1,1,0,0,0,1,1],
            [1,1,0,0,0,1,1],
            [1,1,0,0,0,1,1],
            [1,1,0,0,0,1,1],
            [0,1,1,1,1,1,1],
            [0,0,0,0,0,1,1],
            [0,0,0,0,0,1,1],
            [0,0,0,0,1,1,0],
            [0,0,0,1,1,0,0],
            [0,1,1,1,0,0,0],
        ],
    }

    DIGIT_WIDTH = 7
    DIGIT_HEIGHT = 11
    DIGIT_SPACING = 2
    COLON_WIDTH = 3

    # Colors
    PANEL_COLOR = (30, 30, 35)      # Dark panel background
    DIGIT_COLOR = (255, 230, 180)   # Warm white digits
    SPLIT_LINE = (20, 20, 25)       # Line between flip halves
    COLON_COLOR = (200, 180, 140)   # Dimmer colon

    FLIP_FRAMES = 4
    FRAME_INTERVAL = 0.05

    def __init__(self):
        super().__init__()
        self.prev_minute = None
        self.flip_progress = 0
        self.flipping_digits = []  # Which digit positions are flipping

    @property
    def name(self) -> str:
        return "Flip"

    @property
    def update_interval(self) -> float:
        if self.flip_progress > 0:
            return self.FRAME_INTERVAL
        return 0.5

    def _draw_large_digit(self, pixels, x: int, y: int, digit: str, color: tuple,
                          top_half_only: bool = False, bottom_half_only: bool = False):
        """Draw a large digit at the given position."""
        if digit not in self.LARGE_DIGITS:
            return

        bitmap = self.LARGE_DIGITS[digit]
        mid_row = len(bitmap) // 2

        for row_idx, row in enumerate(bitmap):
            # Handle half-rendering for flip effect
            if top_half_only and row_idx > mid_row:
                continue
            if bottom_half_only and row_idx < mid_row:
                continue

            for col_idx, pixel in enumerate(row):
                if pixel:
                    px = x + col_idx
                    py = y + row_idx
                    if 0 <= px < WIDTH and 0 <= py < HEIGHT:
                        pixels[px, py] = color

    def _draw_panel_background(self, pixels, x: int, y: int, width: int, height: int):
        """Draw the panel background for a digit."""
        for dy in range(height):
            for dx in range(width):
                px, py = x + dx, y + dy
                if 0 <= px < WIDTH and 0 <= py < HEIGHT:
                    pixels[px, py] = self.PANEL_COLOR

        # Draw split line in middle
        mid_y = y + height // 2
        if 0 <= mid_y < HEIGHT:
            for dx in range(width):
                px = x + dx
                if 0 <= px < WIDTH:
                    pixels[px, mid_y] = self.SPLIT_LINE

    def _draw_colon(self, pixels, x: int, y: int):
        """Draw a colon between digit pairs."""
        # Two dots
        dot_y1 = y + 3
        dot_y2 = y + 7
        center_x = x + 1

        for dy in range(2):
            for dx in range(2):
                px1, py1 = center_x + dx, dot_y1 + dy
                px2, py2 = center_x + dx, dot_y2 + dy
                if 0 <= px1 < WIDTH and 0 <= py1 < HEIGHT:
                    pixels[px1, py1] = self.COLON_COLOR
                if 0 <= px2 < WIDTH and 0 <= py2 < HEIGHT:
                    pixels[px2, py2] = self.COLON_COLOR

    def render(self, hour: int, minute: int, second: int) -> Image.Image:
        img = self.create_base_image(BLACK)
        pixels = img.load()

        current_minute = minute
        time_str = f"{hour:02d}{minute:02d}"

        # Check if minute changed (triggers flip)
        if self.prev_minute is not None and current_minute != self.prev_minute:
            self.flip_progress = self.FLIP_FRAMES
            # Determine which digits are changing
            prev_str = f"{hour:02d}{self.prev_minute:02d}"
            self.flipping_digits = [i for i in range(4) if time_str[i] != prev_str[i]]
            self.prev_time_str = prev_str

        # Calculate layout - center everything
        total_width = 4 * self.DIGIT_WIDTH + 3 * self.DIGIT_SPACING + self.COLON_WIDTH
        start_x = (WIDTH - total_width) // 2
        start_y = (HEIGHT - self.DIGIT_HEIGHT) // 2

        # Draw each digit position
        x = start_x
        for i, digit in enumerate(time_str):
            # Draw panel background
            self._draw_panel_background(pixels, x - 1, start_y - 1,
                                        self.DIGIT_WIDTH + 2, self.DIGIT_HEIGHT + 2)

            if self.flip_progress > 0 and i in self.flipping_digits:
                # Animate this digit
                progress = self.flip_progress / self.FLIP_FRAMES
                old_digit = self.prev_time_str[i]

                if progress > 0.5:
                    # First half: old digit, top half flipping away
                    self._draw_large_digit(pixels, x, start_y, old_digit, self.DIGIT_COLOR,
                                           bottom_half_only=True)
                    # Dimmed top half of old digit
                    dim_color = tuple(c // 2 for c in self.DIGIT_COLOR)
                    self._draw_large_digit(pixels, x, start_y, old_digit, dim_color,
                                           top_half_only=True)
                else:
                    # Second half: new digit, bottom half flipping in
                    self._draw_large_digit(pixels, x, start_y, digit, self.DIGIT_COLOR,
                                           top_half_only=True)
                    # Dimmed bottom half of new digit
                    dim_color = tuple(c // 2 for c in self.DIGIT_COLOR)
                    self._draw_large_digit(pixels, x, start_y, digit, dim_color,
                                           bottom_half_only=True)
            else:
                # Normal digit
                self._draw_large_digit(pixels, x, start_y, digit, self.DIGIT_COLOR)

            x += self.DIGIT_WIDTH + self.DIGIT_SPACING

            # Draw colon after hour digits
            if i == 1:
                self._draw_colon(pixels, x, start_y)
                x += self.COLON_WIDTH + self.DIGIT_SPACING

        if self.flip_progress > 0:
            self.flip_progress -= 1

        self.prev_minute = current_minute

        return img
