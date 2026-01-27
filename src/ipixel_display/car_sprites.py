"""Pixel art car sprites for Drivers mode."""

# Colors
B = (0, 0, 0)        # Black outline
W = (255, 255, 255)  # White (unused mostly)
G = (128, 128, 128)  # Grey (rims)
L = (0, 191, 255)    # Light Blue (windows)
_ = None             # Transparent

# Body Colors
BLUE = (0, 87, 183)
ORANGE = (231, 71, 29)
TEAL = (0, 142, 142)
YELLOW = (255, 165, 0)
PURPLE = (106, 44, 145)
RED = (215, 25, 32)

def create_sprite(data, body_color):
    """Convert shorthand data to RGB array."""
    sprite = []
    for row in data:
        sprite_row = []
        for cell in row:
            if cell == 'B': sprite_row.append(B)
            elif cell == 'G': sprite_row.append(G)
            elif cell == 'L': sprite_row.append(L)
            elif cell == 'C': sprite_row.append(body_color)
            else: sprite_row.append(None)
        sprite.append(sprite_row)
    return sprite

# Sedan (Blue)
SEDAN_DATA = [
    "      BBBBBB        ",
    "    BBCCCCBBBB      ",
    "  BBCCLLLLCCCCBB    ",
    "BBCCCCCCCCCCCCCCBB  ",
    "BBCCCCCCCCCCCCCCBB  ",
    "BBBBBBBBBBBBBBBBBB  ",
    "  BBBB      BBBB    ",
    "  BGBB      BGBB    ",
    "  BBBB      BBBB    "
]

# Hatchback (Orange)
HATCHBACK_DATA = [
    "    BBBBBBBB        ",
    "  BBCCCCCCCBB       ",
    "BBCCLLLLCCCCBB      ",
    "BBCCCCCCCCCCCCBB    ",
    "BBCCCCCCCCCCCCBB    ",
    "BBBBBBBBBBBBBBBB    ",
    "  BBBB    BBBB      ",
    "  BGBB    BGBB      ",
    "  BBBB    BBBB      "
]

# Coupe (Teal)
COUPE_DATA = [
    "      BBBBBB        ",
    "    BBCCCCBBBB      ",
    "  BBCCLLLLCCCCBB    ",
    "BBCCCCCCCCCCCCCCBB  ",
    "BBCCCCCCCCCCCCCCBB  ",
    "BBBBBBBBBBBBBBBBBB  ",
    "  BBBB      BBBB    ",
    "  BGBB      BGBB    ",
    "  BBBB      BBBB    "
]

# Convertible (Yellow)
CONVERTIBLE_DATA = [
    "          BB        ",
    "        BBCCB       ",
    "      BBCCCCB       ",
    "BBBBBBCCCCCCCCCCBB  ",
    "BBCCCCCCCCCCCCCCBB  ",
    "BBBBBBBBBBBBBBBBBB  ",
    "  BBBB      BBBB    ",
    "  BGBB      BGBB    ",
    "  BBBB      BBBB    "
]

# Minivan (Purple)
MINIVAN_DATA = [
    "  BBBBBBBBBBBBBB    ",
    "BBCCCCCCCCCCCCCCBB  ",
    "BBCCLLLLLLLLCCCCBB  ",
    "BBCCCCCCCCCCCCCCBB  ",
    "BBCCCCCCCCCCCCCCBB  ",
    "BBBBBBBBBBBBBBBBBB  ",
    "  BBBB      BBBB    ",
    "  BGBB      BGBB    ",
    "  BBBB      BBBB    "
]

# Sports Car (Red)
SPORTS_CAR_DATA = [
    "      BBBBBB        ",
    "    BBCCCCBBBB      ",
    "  BBCCLLLLCCCCBB    ",
    "BBCCCCCCCCCCCCCCBB  ",
    "BBCCCCCCCCCCCCCCBB  ",
    "BBBBBBBBBBBBBBBBBB  ",
    "  BBBB      BBBB    ",
    "  BGBB      BGBB    ",
    "  BBBB      BBBB    "
]

CAR_SPRITES = [
    create_sprite(SEDAN_DATA, BLUE),
    create_sprite(HATCHBACK_DATA, ORANGE),
    create_sprite(COUPE_DATA, TEAL),
    create_sprite(CONVERTIBLE_DATA, YELLOW),
    create_sprite(MINIVAN_DATA, PURPLE),
    create_sprite(SPORTS_CAR_DATA, RED)
]
