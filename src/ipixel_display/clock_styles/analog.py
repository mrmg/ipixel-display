"""Analog clock style - traditional clock face with hands."""

import math
from PIL import Image
from .base import ClockStyle, WIDTH, HEIGHT, BLACK, WHITE


class AnalogClock(ClockStyle):
    """Displays time as an analog clock face with digital readout."""

    # Clock face configuration
    CENTER_X = 16  # Clock face on left side
    CENTER_Y = HEIGHT // 2
    RADIUS = 8

    # Colors
    FACE_COLOR = (40, 40, 50)       # Dark blue-gray face
    HOUR_MARK_COLOR = (100, 100, 120)  # Subtle hour markers
    HOUR_HAND_COLOR = (255, 200, 100)  # Gold hour hand
    MINUTE_HAND_COLOR = (255, 255, 255)  # White minute hand
    CENTER_DOT_COLOR = (200, 200, 200)  # Center dot
    DIGITAL_COLOR = (150, 150, 150)  # Gray for digital time

    @property
    def name(self) -> str:
        return "Analog"

    def _draw_line(self, pixels, x0: int, y0: int, x1: int, y1: int, color: tuple):
        """Draw a line using Bresenham's algorithm."""
        dx = abs(x1 - x0)
        dy = abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy

        while True:
            if 0 <= x0 < WIDTH and 0 <= y0 < HEIGHT:
                pixels[x0, y0] = color

            if x0 == x1 and y0 == y1:
                break

            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x0 += sx
            if e2 < dx:
                err += dx
                y0 += sy

    def _draw_circle_points(self, pixels, cx: int, cy: int, radius: int, color: tuple):
        """Draw points on a circle for the clock face outline."""
        for angle in range(0, 360, 15):  # Points every 15 degrees
            rad = math.radians(angle)
            x = int(cx + radius * math.cos(rad))
            y = int(cy + radius * math.sin(rad))
            if 0 <= x < WIDTH and 0 <= y < HEIGHT:
                pixels[x, y] = color

    def _draw_hour_markers(self, pixels):
        """Draw small markers at 12, 3, 6, 9 positions."""
        markers = [
            (0, -1),   # 12 o'clock (top)
            (1, 0),    # 3 o'clock (right)
            (0, 1),    # 6 o'clock (bottom)
            (-1, 0),   # 9 o'clock (left)
        ]

        for dx, dy in markers:
            x = self.CENTER_X + int(dx * (self.RADIUS - 1))
            y = self.CENTER_Y + int(dy * (self.RADIUS - 1))
            if 0 <= x < WIDTH and 0 <= y < HEIGHT:
                pixels[x, y] = self.HOUR_MARK_COLOR

    def render(self, hour: int, minute: int, second: int) -> Image.Image:
        img = self.create_base_image(BLACK)
        pixels = img.load()

        # Draw clock face outline
        self._draw_circle_points(pixels, self.CENTER_X, self.CENTER_Y, self.RADIUS, self.FACE_COLOR)

        # Draw hour markers
        self._draw_hour_markers(pixels)

        # Calculate hand angles (0 = 12 o'clock, clockwise)
        # Hour hand: moves 30 degrees per hour, plus 0.5 degrees per minute
        hour_angle = ((hour % 12) * 30 + minute * 0.5 - 90) * math.pi / 180
        # Minute hand: moves 6 degrees per minute
        minute_angle = (minute * 6 - 90) * math.pi / 180

        # Draw hour hand (shorter)
        hour_length = self.RADIUS - 4
        hour_end_x = int(self.CENTER_X + hour_length * math.cos(hour_angle))
        hour_end_y = int(self.CENTER_Y + hour_length * math.sin(hour_angle))
        self._draw_line(pixels, self.CENTER_X, self.CENTER_Y, hour_end_x, hour_end_y, self.HOUR_HAND_COLOR)

        # Draw minute hand (longer)
        minute_length = self.RADIUS - 2
        minute_end_x = int(self.CENTER_X + minute_length * math.cos(minute_angle))
        minute_end_y = int(self.CENTER_Y + minute_length * math.sin(minute_angle))
        self._draw_line(pixels, self.CENTER_X, self.CENTER_Y, minute_end_x, minute_end_y, self.MINUTE_HAND_COLOR)

        # Draw center dot
        pixels[self.CENTER_X, self.CENTER_Y] = self.CENTER_DOT_COLOR

        # Draw digital time on the right side
        time_str = f"{hour:02d}:{minute:02d}"
        time_width = self.get_text_width(time_str)
        time_x = self.CENTER_X + self.RADIUS + 8
        time_y = (HEIGHT - 5) // 2  # Center vertically (font is 5px tall)

        self.render_text(img, time_str, time_x, time_y, self.DIGITAL_COLOR)

        return img
