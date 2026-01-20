"""Text clock style - spells out time in words."""

from PIL import Image
from .base import ClockStyle, WIDTH, HEIGHT, BLACK, WHITE


class TextClock(ClockStyle):
    """Displays time with numbers spelled as words (TWENTY THREE : FIFTY SEVEN)."""

    # Word mapping for numbers 0-59
    ONES = ['', 'ONE', 'TWO', 'THREE', 'FOUR', 'FIVE', 'SIX', 'SEVEN', 'EIGHT', 'NINE']
    TEENS = ['TEN', 'ELEVEN', 'TWELVE', 'THIRTEEN', 'FOURTEEN', 'FIFTEEN',
             'SIXTEEN', 'SEVENTEEN', 'EIGHTEEN', 'NINETEEN']
    TENS = ['', '', 'TWENTY', 'THIRTY', 'FORTY', 'FIFTY']

    # Colors
    HOUR_COLOR = (255, 200, 100)   # Warm gold for hours
    MINUTE_COLOR = (100, 200, 255)  # Cool blue for minutes

    @property
    def name(self) -> str:
        return "Text"

    def _number_to_words(self, n: int) -> str:
        """Convert a number 0-59 to words."""
        if n == 0:
            return ""  # On the hour - show nothing
        elif n < 10:
            return f"OH {self.ONES[n]}"
        elif n < 20:
            return self.TEENS[n - 10]
        else:
            tens = n // 10
            ones = n % 10
            if ones == 0:
                return self.TENS[tens]
            else:
                return f"{self.TENS[tens]} {self.ONES[ones]}"

    def _hour_to_words(self, h: int) -> str:
        """Convert hour 0-23 to words."""
        if h == 0:
            return "MIDNIGHT"
        elif h < 10:
            return self.ONES[h]
        elif h < 20:
            return self.TEENS[h - 10]
        else:
            tens = h // 10
            ones = h % 10
            if ones == 0:
                return self.TENS[tens]
            else:
                return f"{self.TENS[tens]} {self.ONES[ones]}"

    def render(self, hour: int, minute: int, second: int) -> Image.Image:
        img = self.create_base_image(BLACK)

        hour_words = self._hour_to_words(hour)
        minute_words = self._number_to_words(minute)

        hour_width = self.get_text_width(hour_words)

        if minute_words:
            # Two lines - hour on top, minutes below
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
        else:
            # On the hour - just show hour centered vertically
            hour_x = (WIDTH - hour_width) // 2
            hour_y = (HEIGHT - 5) // 2  # Center vertically
            self.render_text(img, hour_words, hour_x, hour_y, self.HOUR_COLOR)

        return img
