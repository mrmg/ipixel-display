"""Fade clock style - digits cross-fade when changing."""

from PIL import Image
from .base import ClockStyle, WIDTH, HEIGHT, BLACK, WHITE


class FadeClock(ClockStyle):
    """Displays time with cross-fade transitions on digit changes."""

    TIME_COLOR = (200, 200, 255)  # Slightly blue-tinted white
    FADE_FRAMES = 6
    FRAME_INTERVAL = 0.08

    def __init__(self):
        super().__init__()
        self.prev_time = None
        self.fade_progress = 0  # 0 = no fade, 1-FADE_FRAMES = fading
        self.prev_hour = None
        self.prev_minute = None

    @property
    def name(self) -> str:
        return "Fade"

    @property
    def update_interval(self) -> float:
        if self.fade_progress > 0:
            return self.FRAME_INTERVAL  # Fast updates during fade
        return 0.5

    def render(self, hour: int, minute: int, second: int) -> Image.Image:
        img = self.create_base_image(BLACK)

        current_time = f"{hour:02d}:{minute:02d}"
        time_width = self.get_text_width(current_time)
        time_x = (WIDTH - time_width) // 2
        time_y = (HEIGHT - 5) // 2

        # Check if time changed
        if self.prev_time is not None and current_time != self.prev_time:
            self.fade_progress = self.FADE_FRAMES
            self.prev_hour = self.prev_time[:2]
            self.prev_minute = self.prev_time[3:5]

        if self.fade_progress > 0:
            # Cross-fade animation
            alpha = 1.0 - (self.fade_progress / self.FADE_FRAMES)

            # Render old time fading out
            old_alpha = 1.0 - alpha
            if old_alpha > 0:
                old_time = f"{self.prev_hour}:{self.prev_minute}"
                old_color = tuple(int(c * old_alpha) for c in self.TIME_COLOR)
                self.render_text(img, old_time, time_x, time_y, old_color)

            # Render new time fading in
            new_color = tuple(int(c * alpha) for c in self.TIME_COLOR)
            self.render_text(img, current_time, time_x, time_y, new_color)

            self.fade_progress -= 1
        else:
            # Normal render
            self.render_text(img, current_time, time_x, time_y, self.TIME_COLOR)

        self.prev_time = current_time

        # Subtle pulse indicator
        if second % 2 == 0:
            pixels = img.load()
            pixels[WIDTH // 2, HEIGHT - 1] = (50, 50, 80)

        return img
