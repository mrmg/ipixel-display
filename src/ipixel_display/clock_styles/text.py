"""Text clock style - spells out time in words."""

from PIL import Image
from .base import ClockStyle, WIDTH, HEIGHT, BLACK, WHITE


class TextClock(ClockStyle):
    """Displays time with digits spelled as words."""

    # Word mapping for digits
    DIGIT_WORDS = {
        '0': 'ZERO',
        '1': 'ONE',
        '2': 'TWO',
        '3': 'THREE',
        '4': 'FOUR',
        '5': 'FIVE',
        '6': 'SIX',
        '7': 'SEVEN',
        '8': 'EIGHT',
        '9': 'NINE',
    }

    # Colors
    HOUR_COLOR = (255, 200, 100)   # Warm gold for hours
    MINUTE_COLOR = (100, 200, 255)  # Cool blue for minutes

    @property
    def name(self) -> str:
        return "Text"

    def _time_to_words(self, hour: int, minute: int) -> tuple[str, str]:
        """Convert time to word representations."""
        h_str = f"{hour:02d}"
        m_str = f"{minute:02d}"

        hour_words = f"{self.DIGIT_WORDS[h_str[0]]} {self.DIGIT_WORDS[h_str[1]]}"
        minute_words = f"{self.DIGIT_WORDS[m_str[0]]} {self.DIGIT_WORDS[m_str[1]]}"

        return hour_words, minute_words

    def render(self, hour: int, minute: int, second: int) -> Image.Image:
        img = self.create_base_image(BLACK)

        hour_words, minute_words = self._time_to_words(hour, minute)

        # Calculate positions - two lines centered
        hour_width = self.get_text_width(hour_words)
        minute_width = self.get_text_width(minute_words)

        # Line 1: Hours at y=2
        hour_x = (WIDTH - hour_width) // 2
        self.render_text(img, hour_words, hour_x, 2, self.HOUR_COLOR)

        # Line 2: Minutes at y=12
        minute_x = (WIDTH - minute_width) // 2
        self.render_text(img, minute_words, minute_x, 12, self.MINUTE_COLOR)

        # Subtle colon indicator between lines - blinks with seconds
        if second % 2 == 0:
            pixels = img.load()
            colon_x = WIDTH // 2
            pixels[colon_x, 9] = (80, 80, 80)

        return img
