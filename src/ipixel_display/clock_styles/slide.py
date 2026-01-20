"""Slide clock style - digits slide up when changing."""

from PIL import Image
from .base import ClockStyle, WIDTH, HEIGHT, BLACK, WHITE, CHAR_HEIGHT


class SlideClock(ClockStyle):
    """Displays time with slide-up transitions on digit changes."""

    TIME_COLOR = (255, 220, 150)  # Warm white
    SLIDE_FRAMES = 5
    FRAME_INTERVAL = 0.06

    def __init__(self):
        super().__init__()
        self.prev_time = None
        self.slide_progress = 0
        self.prev_digits = None

    @property
    def name(self) -> str:
        return "Slide"

    @property
    def update_interval(self) -> float:
        if self.slide_progress > 0:
            return self.FRAME_INTERVAL
        return 0.5

    def _render_digit_at_y(self, img: Image.Image, char: str, x: int, y: int, color: tuple):
        """Render a single digit at a specific y position with clipping."""
        if char not in self.font_map:
            return

        pixels = img.load()
        bitmap = self.font_map[char.upper()]

        for row_idx, row in enumerate(bitmap):
            for col_idx, pixel in enumerate(row):
                if pixel:
                    px = x + col_idx
                    py = y + row_idx
                    if 0 <= px < WIDTH and 0 <= py < HEIGHT:
                        pixels[px, py] = color

    def render(self, hour: int, minute: int, second: int) -> Image.Image:
        img = self.create_base_image(BLACK)

        current_time = f"{hour:02d}:{minute:02d}"
        time_width = self.get_text_width(current_time)
        base_x = (WIDTH - time_width) // 2
        base_y = (HEIGHT - 5) // 2

        # Check if time changed
        if self.prev_time is not None and current_time != self.prev_time:
            self.slide_progress = self.SLIDE_FRAMES
            self.prev_digits = self.prev_time

        if self.slide_progress > 0 and self.prev_digits:
            # Slide animation
            progress = 1.0 - (self.slide_progress / self.SLIDE_FRAMES)
            offset = int(progress * (CHAR_HEIGHT + 2))

            # Render each character position
            x = base_x
            for i, (old_char, new_char) in enumerate(zip(self.prev_digits, current_time)):
                if old_char != new_char and old_char != ':' and new_char != ':':
                    # Animate this digit
                    # Old digit slides up and out
                    old_y = base_y - offset
                    # Fade out old digit
                    old_alpha = 1.0 - progress
                    old_color = tuple(int(c * old_alpha) for c in self.TIME_COLOR)
                    self._render_digit_at_y(img, old_char, x, old_y, old_color)

                    # New digit slides up from below
                    new_y = base_y + CHAR_HEIGHT + 2 - offset
                    # Fade in new digit
                    new_alpha = progress
                    new_color = tuple(int(c * new_alpha) for c in self.TIME_COLOR)
                    self._render_digit_at_y(img, new_char, x, new_y, new_color)
                else:
                    # Static character
                    self._render_digit_at_y(img, new_char, x, base_y, self.TIME_COLOR)

                # Advance x position
                if i < len(current_time) - 1:
                    char_width = 3  # All chars are 3 wide
                    next_char = current_time[i + 1] if i + 1 < len(current_time) else ' '
                    if current_time[i] not in {':', ' '} and next_char not in {':', ' '}:
                        x += char_width + 1
                    else:
                        x += char_width

            self.slide_progress -= 1
        else:
            # Normal render
            self.render_text(img, current_time, base_x, base_y, self.TIME_COLOR)

        self.prev_time = current_time

        return img
