"""Starfield clock style - time display with animated star background."""

import random
from PIL import Image
from .base import ClockStyle, WIDTH, HEIGHT, BLACK, WHITE


class Star:
    """A single star in the starfield."""

    def __init__(self):
        self.reset()

    def reset(self, from_right: bool = False):
        """Reset star to a new position."""
        if from_right:
            self.x = WIDTH + random.randint(0, 10)
        else:
            self.x = random.uniform(0, WIDTH)
        self.y = random.randint(0, HEIGHT - 1)
        self.speed = random.uniform(0.3, 1.5)
        self.brightness = random.randint(60, 255)

    def update(self):
        """Move the star left."""
        self.x -= self.speed
        if self.x < 0:
            self.reset(from_right=True)

    @property
    def color(self) -> tuple:
        """Get the star's color based on brightness."""
        b = self.brightness
        # Slight blue tint for distant stars
        return (b, b, min(255, int(b * 1.1)))


class StarfieldClock(ClockStyle):
    """Displays time with an animated starfield background."""

    NUM_STARS = 25
    TIME_COLOR = (255, 255, 255)
    TIME_SHADOW = (0, 0, 40)

    def __init__(self):
        super().__init__()
        self.stars = [Star() for _ in range(self.NUM_STARS)]

    @property
    def name(self) -> str:
        return "Starfield"

    @property
    def update_interval(self) -> float:
        return 0.1  # Faster updates for smooth animation

    def render(self, hour: int, minute: int, second: int) -> Image.Image:
        img = self.create_base_image((0, 0, 10))  # Very dark blue background
        pixels = img.load()

        # Update and draw stars
        for star in self.stars:
            star.update()
            x, y = int(star.x), int(star.y)
            if 0 <= x < WIDTH and 0 <= y < HEIGHT:
                pixels[x, y] = star.color

        # Draw time centered with subtle shadow for readability
        time_str = f"{hour:02d}:{minute:02d}"
        time_width = self.get_text_width(time_str)
        time_x = (WIDTH - time_width) // 2
        time_y = (HEIGHT - 5) // 2

        # Shadow (offset by 1 pixel)
        self.render_text(img, time_str, time_x + 1, time_y + 1, self.TIME_SHADOW)
        # Main text
        self.render_text(img, time_str, time_x, time_y, self.TIME_COLOR)

        return img
