"""Particles clock style - floating firefly-like particles."""

import random
import math
from PIL import Image
from .base import ClockStyle, WIDTH, HEIGHT, BLACK


class Particle:
    """A single floating particle."""

    def __init__(self):
        self.reset()
        # Start at random position
        self.x = random.uniform(0, WIDTH)
        self.y = random.uniform(0, HEIGHT)

    def reset(self):
        """Initialize particle properties."""
        self.x = random.uniform(0, WIDTH)
        self.y = random.uniform(0, HEIGHT)
        self.vx = random.uniform(-0.3, 0.3)
        self.vy = random.uniform(-0.2, 0.2)
        self.phase = random.uniform(0, 2 * math.pi)  # For pulsing
        self.pulse_speed = random.uniform(0.1, 0.3)
        self.base_brightness = random.randint(100, 200)

    def update(self):
        """Update particle position and state."""
        self.x += self.vx
        self.y += self.vy
        self.phase += self.pulse_speed

        # Bounce off edges
        if self.x < 0 or self.x >= WIDTH:
            self.vx = -self.vx
            self.x = max(0, min(WIDTH - 1, self.x))
        if self.y < 0 or self.y >= HEIGHT:
            self.vy = -self.vy
            self.y = max(0, min(HEIGHT - 1, self.y))

        # Occasional random direction change
        if random.random() < 0.02:
            self.vx += random.uniform(-0.1, 0.1)
            self.vy += random.uniform(-0.1, 0.1)
            # Clamp velocity
            self.vx = max(-0.5, min(0.5, self.vx))
            self.vy = max(-0.4, min(0.4, self.vy))

    @property
    def brightness(self) -> int:
        """Get current brightness (pulses over time)."""
        pulse = (math.sin(self.phase) + 1) / 2  # 0 to 1
        return int(self.base_brightness * (0.5 + 0.5 * pulse))

    @property
    def color(self) -> tuple:
        """Get warm orange/yellow color."""
        b = self.brightness
        return (b, int(b * 0.6), int(b * 0.1))  # Orange-ish


class ParticlesClock(ClockStyle):
    """Displays time with floating particle effects."""

    NUM_PARTICLES = 18
    TIME_COLOR = (255, 255, 255)

    def __init__(self):
        super().__init__()
        self.particles = [Particle() for _ in range(self.NUM_PARTICLES)]

    @property
    def name(self) -> str:
        return "Particles"

    @property
    def update_interval(self) -> float:
        return 0.1

    def render(self, hour: int, minute: int, second: int) -> Image.Image:
        img = self.create_base_image((5, 5, 10))  # Very dark background
        pixels = img.load()

        # Update and draw particles
        for particle in self.particles:
            particle.update()
            x, y = int(particle.x), int(particle.y)
            if 0 <= x < WIDTH and 0 <= y < HEIGHT:
                # Draw particle with slight glow
                pixels[x, y] = particle.color
                # Add dimmer pixels around for glow effect
                glow_color = tuple(c // 4 for c in particle.color)
                for dx, dy in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                    gx, gy = x + dx, y + dy
                    if 0 <= gx < WIDTH and 0 <= gy < HEIGHT:
                        # Blend with existing
                        existing = pixels[gx, gy]
                        blended = tuple(min(255, existing[i] + glow_color[i]) for i in range(3))
                        pixels[gx, gy] = blended

        # Draw time centered
        time_str = f"{hour:02d}:{minute:02d}"
        time_width = self.get_text_width(time_str)
        time_x = (WIDTH - time_width) // 2
        time_y = (HEIGHT - 5) // 2

        self.render_text(img, time_str, time_x, time_y, self.TIME_COLOR)

        return img
