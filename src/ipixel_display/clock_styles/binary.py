"""Binary clock style - displays time in BCD (Binary Coded Decimal)."""

from PIL import Image
from .base import ClockStyle, WIDTH, HEIGHT, BLACK, CYAN


class BinaryClock(ClockStyle):
    """Displays time as binary digits (BCD format)."""

    # Colors
    BIT_ON = (0, 200, 255)   # Bright cyan for 1
    BIT_OFF = (20, 40, 50)   # Dim blue-gray for 0
    SEPARATOR = (100, 100, 100)  # Gray for colon

    # Layout configuration
    BIT_SIZE = 2  # 2x2 pixels per bit
    BIT_SPACING = 1
    DIGIT_SPACING = 3
    GROUP_SPACING = 6  # Space between hours and minutes

    @property
    def name(self) -> str:
        return "Binary"

    def _draw_bit(self, pixels, x: int, y: int, is_on: bool):
        """Draw a single bit as a 2x2 block."""
        color = self.BIT_ON if is_on else self.BIT_OFF
        for dy in range(self.BIT_SIZE):
            for dx in range(self.BIT_SIZE):
                px, py = x + dx, y + dy
                if 0 <= px < WIDTH and 0 <= py < HEIGHT:
                    pixels[px, py] = color

    def _draw_digit(self, pixels, x: int, y: int, digit: int):
        """Draw a single digit in binary (4 bits, top to bottom = MSB to LSB)."""
        for bit in range(4):
            bit_value = (digit >> (3 - bit)) & 1
            bit_y = y + bit * (self.BIT_SIZE + self.BIT_SPACING)
            self._draw_bit(pixels, x, bit_y, bit_value == 1)

    def _draw_colon(self, pixels, x: int, y: int):
        """Draw a colon separator."""
        # Two dots vertically centered
        dot_y1 = y + 3
        dot_y2 = y + 9
        pixels[x, dot_y1] = self.SEPARATOR
        pixels[x, dot_y2] = self.SEPARATOR

    def render(self, hour: int, minute: int, second: int) -> Image.Image:
        img = self.create_base_image(BLACK)
        pixels = img.load()

        # Split into individual digits
        h1, h0 = hour // 10, hour % 10
        m1, m0 = minute // 10, minute % 10

        # Calculate total width for centering
        digit_width = self.BIT_SIZE
        colon_width = 2
        total_width = (
            4 * digit_width +  # 4 digits
            3 * self.DIGIT_SPACING +  # spacing between digits in same group
            self.GROUP_SPACING +  # spacing between hour and minute
            colon_width  # colon
        )

        start_x = (WIDTH - total_width) // 2
        start_y = (HEIGHT - (4 * self.BIT_SIZE + 3 * self.BIT_SPACING)) // 2

        # Draw hour digits
        x = start_x
        self._draw_digit(pixels, x, start_y, h1)
        x += digit_width + self.DIGIT_SPACING
        self._draw_digit(pixels, x, start_y, h0)

        # Draw colon
        x += digit_width + self.GROUP_SPACING // 2
        self._draw_colon(pixels, x, start_y)

        # Draw minute digits
        x += colon_width + self.GROUP_SPACING // 2
        self._draw_digit(pixels, x, start_y, m1)
        x += digit_width + self.DIGIT_SPACING
        self._draw_digit(pixels, x, start_y, m0)

        # Add subtle second indicator - pulse the bottom row every second
        if second % 2 == 0:
            for i in range(WIDTH):
                if pixels[i, HEIGHT - 1] == BLACK:
                    pixels[i, HEIGHT - 1] = (10, 20, 30)

        return img
