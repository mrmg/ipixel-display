"""
Football app for iPIXEL display.
Handles demo mode and live Premier League match display.
"""

import asyncio
import sys
from typing import Optional, Dict, List, Tuple
from pathlib import Path

from PIL import Image

from .websocket_client import WebSocketDisplayClient
from .input_handler import AsyncKeyboardInput
from .display_utils import show_loading_screen, responsive_wait, run_subprocess_async

# Team colors - keys match API shortName values
TEAM_COLORS = {
    "Arsenal": "red",
    "Aston Villa": "purple",
    "Bournemouth": "red",
    "Brentford": "red",
    "Brighton Hove": "blue",  # API shortName
    "Brighton": "blue",       # Fallback
    "Burnley": "purple",
    "Chelsea": "blue",
    "Crystal Palace": "blue",
    "Everton": "blue",
    "Fulham": "white",
    "Liverpool": "red",
    "Luton": "orange",        # API shortName
    "Luton Town": "orange",   # Fallback
    "Man City": "blue",       # API shortName
    "Manchester City": "blue", # Fallback
    "Man United": "red",      # API shortName
    "Manchester United": "red", # Fallback
    "Newcastle": "black",     # API shortName
    "Newcastle United": "black", # Fallback
    "Nott'm Forest": "red",   # API shortName
    "Nottingham Forest": "red", # Fallback
    "Sheffield Utd": "red",   # API shortName
    "Sheffield United": "red", # Fallback
    "Tottenham": "white",     # API shortName
    "Tottenham Hotspur": "white", # Fallback
    "Wolves": "gold",         # API shortName
    "Wolverhampton Wanderers": "gold", # Fallback
    "Southampton": "red",
    "West Ham": "purple",     # API shortName
    "West Ham United": "purple", # Fallback
    "Ipswich": "blue",        # API shortName
    "Ipswich Town": "blue",   # Fallback
    "Leicester": "blue",      # API shortName
    "Leicester City": "blue", # Fallback
}

# Short names for teams > 14 characters (displayed with max 14 chars)
TEAM_SHORT_NAMES = {
    "Manchester City": "Man City",
    "Manchester United": "Man Utd",
    "Newcastle United": "Newcastle",
    "Nottingham Forest": "Nott'm Forest",
    "Sheffield United": "Sheffield Utd",
    "Tottenham Hotspur": "Tottenham",
    "Wolverhampton Wanderers": "Wolves",
}

# Color name to hex mapping
COLOR_HEX = {
    "red": "ff0000",
    "blue": "0000ff",
    "white": "ffffff",
    "purple": "800080",
    "orange": "ffa500",
    "black": "000000",
    "gold": "ffd700",
    "green": "00ff00",
    "amber": "ffbf00",
}

# Display dimensions
WIDTH = 64
HEIGHT = 20

# Bitmap font constants
CHAR_WIDTH = 3
CHAR_HEIGHT = 5
CHAR_SPACING = 1


def get_team_color_hex(team_name: str) -> str:
    """Get hex color for a team."""
    color_name = TEAM_COLORS.get(team_name, "white")
    return COLOR_HEX.get(color_name, "ffffff")


def get_short_team_name(team_name: str) -> str:
    """Get short team name for display (max 14 chars)."""
    if team_name in TEAM_SHORT_NAMES:
        return TEAM_SHORT_NAMES[team_name]
    return team_name[:14]


def load_font_map() -> dict:
    """Load font map from spritesheet."""
    current_dir = Path(__file__).parent
    spritesheet_path = current_dir / "font_spritesheet.png"
    
    if not spritesheet_path.exists():
        # Try ipixel_output path
        ipixel_output_dir = Path(__file__).resolve().parents[1] / "ipixel_output" / "src" / "ipixel_output"
        spritesheet_path = ipixel_output_dir / "font_spritesheet.png"
    
    if not spritesheet_path.exists():
        raise FileNotFoundError(f"Font spritesheet not found at {spritesheet_path}")
    
    img = Image.open(spritesheet_path)
    pixels = img.load()
    
    font_map = {}
    
    chars_row1 = "1234567890ABCDEFGHIJK</%"
    chars_row2 = "LMNOPQRSTUVWXYZ:,.!?&>\\-"
    
    all_chars = [
        (chars_row1, 0),
        (chars_row2, 5)
    ]
    
    for chars, start_y in all_chars:
        for i, char in enumerate(chars):
            bitmap = []
            x_offset = i * CHAR_WIDTH
            
            for y in range(CHAR_HEIGHT):
                row = []
                for x in range(CHAR_WIDTH):
                    try:
                        px = pixels[x_offset + x, start_y + y]
                        if isinstance(px, int):
                            is_on = px > 0
                        elif isinstance(px, tuple) or isinstance(px, list):
                            is_on = px[0] > 0 or px[1] > 0 or px[2] > 0
                        else:
                            is_on = False
                    except IndexError:
                        is_on = False
                    row.append(1 if is_on else 0)
                bitmap.append(row)
            
            font_map[char] = bitmap
    
    font_map[' '] = [[0, 0] for _ in range(CHAR_HEIGHT)]
    
    return font_map


def get_text_width(text: str, font_map: dict) -> int:
    """Calculate width of text in pixels."""
    if len(text) == 0:
        return 0
    
    text_upper = text.upper()
    total_width = 0
    for i, char in enumerate(text_upper):
        if char not in font_map:
            char = '?'
        bitmap = font_map[char]
        char_width = len(bitmap[0]) if bitmap else CHAR_WIDTH
        total_width += char_width
        if i < len(text_upper) - 1:
            next_char = text_upper[i + 1]
            if char not in {':', ' '} and next_char not in {':', ' '}:
                total_width += CHAR_SPACING
    
    return total_width


def render_text(img: Image.Image, text: str, x: int, y: int, color: tuple, font_map: dict) -> int:
    """Render text to image and return new x position."""
    pixels = img.load()
    current_x = x
    text_upper = text.upper()
    
    for i, char in enumerate(text_upper):
        if char not in font_map:
            char = '?'
        
        bitmap = font_map[char]
        char_width = len(bitmap[0]) if bitmap else CHAR_WIDTH
        
        if current_x > img.width:
            break
            
        for row_idx, row in enumerate(bitmap):
            for col_idx, pixel in enumerate(row):
                if pixel:
                    px = current_x + col_idx
                    py = y + row_idx
                    if 0 <= px < img.width and 0 <= py < img.height:
                        pixels[px, py] = color
        
        if i < len(text_upper) - 1:
            next_char = text_upper[i + 1]
            if char not in {':', ' '} and next_char not in {':', ' '}:
                current_x += CHAR_SPACING
        current_x += char_width
    
    return current_x


def hex_to_rgb(hex_color: str) -> tuple:
    """Convert hex color to RGB tuple."""
    hex_color = hex_color.lstrip('#')
    return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))


def create_score_image(home_team: str, away_team: str, home_score: int, away_score: int, 
                       minute: int, home_color: str, away_color: str) -> Image.Image:
    """Create an image displaying the score."""
    img = Image.new('RGB', (WIDTH, HEIGHT), color=(0, 0, 0))
    
    try:
        font_map = load_font_map()
    except FileNotFoundError:
        # If font not found, return blank image
        return img
    
    home_color_rgb = hex_to_rgb(home_color)
    away_color_rgb = hex_to_rgb(away_color)
    score_color_rgb = hex_to_rgb("ffbf00")  # amber for scores
    time_color_rgb = hex_to_rgb("ffbf00")   # amber for time
    
    # Get short team names (max 14 chars)
    home_name = get_short_team_name(home_team)
    away_name = get_short_team_name(away_team)
    
    # Format score
    home_score_str = str(home_score)
    away_score_str = str(away_score)
    
    # Format time (e.g., "93" or "FT")
    if minute >= 90:
        time_str = "FT"
    else:
        time_str = str(minute)
    
    # Calculate positions
    # Row 0: Home team and score
    # Row 1: Away team and score
    # Row 2: Time
    
    # Home team position (left side)
    home_x = 0
    home_y = 0
    render_text(img, home_name, home_x, home_y, home_color_rgb, font_map)
    
    # Home score position (right side of row 0)
    home_score_width = get_text_width(home_score_str, font_map)
    home_score_x = WIDTH - home_score_width
    render_text(img, home_score_str, home_score_x, home_y, score_color_rgb, font_map)
    
    # Away team position (left side of row 1)
    away_x = 0
    away_y = CHAR_HEIGHT + 1
    render_text(img, away_name, away_x, away_y, away_color_rgb, font_map)
    
    # Away score position (right side of row 1)
    away_score_width = get_text_width(away_score_str, font_map)
    away_score_x = WIDTH - away_score_width
    render_text(img, away_score_str, away_score_x, away_y, score_color_rgb, font_map)
    
    # Time position (bottom right)
    time_y = HEIGHT - CHAR_HEIGHT - 1
    time_width = get_text_width(time_str, font_map)
    time_x = WIDTH - time_width
    render_text(img, time_str, time_x, time_y, time_color_rgb, font_map)
    
    return img


async def get_live_pl_matches() -> List[Dict]:
    """Fetch live Premier League matches asynchronously without blocking the event loop."""
    try:
        import json
        # Non-blocking subprocess call - allows quit detection during fetch
        returncode, stdout, stderr = await run_subprocess_async(
            ["football-data", "--competition", "PL", "--status", "IN_PLAY", "--format", "json"],
            timeout=10.0
        )

        if returncode == 0 and stdout.strip():
            matches = json.loads(stdout)
            if isinstance(matches, list):
                return matches
            elif isinstance(matches, dict) and "matches" in matches:
                return matches["matches"]
        return []
    except (json.JSONDecodeError, FileNotFoundError) as e:
        print(f"Error fetching live matches: {e}", file=sys.stderr)
        return []


class FootballApp:
    """App for displaying football scores (demo and live modes)."""
    
    def __init__(self, client: WebSocketDisplayClient, verbose: bool = False):
        self.client = client
        self.verbose = verbose
        self.running = False
        self.mode = "demo"  # "demo" or "live"
        self.demo_matches = [
            {"home_team": "Liverpool", "away_team": "Manchester City", "home_score": 3, "away_score": 1, "minute": 93},
            {"home_team": "Chelsea", "away_team": "Arsenal", "home_score": 1, "away_score": 1, "minute": 67},
        ]
        self.current_demo_index = 0
    
    async def display_once(
        self,
        match: Dict,
        keyboard: Optional[AsyncKeyboardInput] = None,
        duration: float = 15.0,
        interrupt_check = None
    ) -> int:
        """
        Display a single football match score.
        
        Args:
            match: Match dict with keys: home_team, away_team, home_score, away_score, minute
            keyboard: Optional keyboard input handler for interrupt checking.
            duration: How long to display in seconds (default: 15)
            interrupt_check: Optional callable that returns True if should interrupt
        
        Returns:
            Duration in seconds that the match was displayed.
        """
        # Use short names for display and color lookup (matches TEAM_COLORS keys)
        home_team = match.get("home_team_short") or match.get("home_team", "???")
        away_team = match.get("away_team_short") or match.get("away_team", "???")
        home_score = match.get("home_score", 0)
        away_score = match.get("away_score", 0)
        minute = match.get("minute", 0)

        home_color = get_team_color_hex(home_team)
        away_color = get_team_color_hex(away_team)

        score_img = create_score_image(
            home_team,
            away_team,
            home_score,
            away_score,
            minute,
            home_color,
            away_color
        )
        
        import tempfile
        import os
        with tempfile.NamedTemporaryFile(suffix=".bmp", delete=False) as tmp:
            score_img.save(tmp.name, format='BMP')
            tmp_path = tmp.name
        
        try:
            await self.client.send_image(tmp_path)
        except Exception as e:
            if self.verbose:
                print(f"Error sending score image: {e}", file=sys.stderr)
        finally:
            try:
                os.unlink(tmp_path)
            except:
                pass
        
        iterations = int(duration * 10)
        for _ in range(iterations):
            if keyboard and keyboard.get_key() == "QUIT":
                self.running = False
                return int(duration)
            if interrupt_check and interrupt_check():
                return int(duration)
            await asyncio.sleep(0.1)
        
        return int(duration)
    
    async def run_demo(self, keyboard: AsyncKeyboardInput):
        """Run demo mode with fixed scores cycling through matches."""
        self.running = True
        self.current_demo_index = 0
        
        while self.running:
            match = self.demo_matches[self.current_demo_index]
            home_color = get_team_color_hex(match["home_team"])
            away_color = get_team_color_hex(match["away_team"])
            
            # Create score image
            score_img = create_score_image(
                match["home_team"],
                match["away_team"],
                match["home_score"],
                match["away_score"],
                match["minute"],
                home_color,
                away_color
            )
            
            # Save temporary image and send
            import tempfile
            with tempfile.NamedTemporaryFile(suffix=".bmp", delete=False) as tmp:
                score_img.save(tmp.name, format='BMP')
                tmp_path = tmp.name
            
            try:
                await self.client.send_image(tmp_path)
            except Exception as e:
                if self.verbose:
                    print(f"Error sending score image: {e}", file=sys.stderr)
            
            import os
            try:
                os.unlink(tmp_path)
            except:
                pass
            
            # Check for quit every 100ms and cycle matches every 15 seconds
            for i in range(600):  # 60 seconds total
                if not self.running:
                    break
                key = keyboard.get_key()
                if key == "QUIT":
                    self.running = False
                    return
                # Cycle to next demo match every 15 seconds (150 iterations)
                if i > 0 and i % 150 == 0:
                    self.current_demo_index = (self.current_demo_index + 1) % len(self.demo_matches)
                    break  # Break inner loop to show next match
                await asyncio.sleep(0.1)
    
    async def run_live(self, keyboard: AsyncKeyboardInput):
        """Run live mode showing Premier League matches, cycling 15sec/match, polling every 60sec."""
        self.running = True
        matches = []
        
        while self.running:
            # Poll for live matches every 60 seconds
            matches = await get_live_pl_matches()
            
            if not matches:
                # No live games - show "NO LIVE"
                await self.client.send_text(
                    "NO LIVE",
                    animation=0,
                    speed=0,
                    font="CUSONG",
                    color="ff0000"
                )
                
                # Wait and check for quit, poll again after 60 seconds
                for _ in range(600):  # 60 seconds
                    if not self.running:
                        break
                    key = keyboard.get_key()
                    if key == "QUIT":
                        self.running = False
                        return
                    await asyncio.sleep(0.1)
                continue
            
            # Show each live match for 15 seconds, then cycle
            for match in matches:
                if not self.running:
                    break

                # Use short names for display and color lookup (matches TEAM_COLORS keys)
                home_team = match.get("home_team_short") or match.get("home_team", "???")
                away_team = match.get("away_team_short") or match.get("away_team", "???")
                home_score = match.get("home_score", 0)
                away_score = match.get("away_score", 0)
                minute = match.get("minute", 0)

                home_color = get_team_color_hex(home_team)
                away_color = get_team_color_hex(away_team)
                
                # Create score image
                score_img = create_score_image(
                    home_team,
                    away_team,
                    home_score,
                    away_score,
                    minute,
                    home_color,
                    away_color
                )
                
                # Save temporary image and send
                import tempfile
                with tempfile.NamedTemporaryFile(suffix=".bmp", delete=False) as tmp:
                    score_img.save(tmp.name, format='BMP')
                    tmp_path = tmp.name
                
                try:
                    await self.client.send_image(tmp_path)
                except Exception as e:
                    if self.verbose:
                        print(f"Error sending score image: {e}", file=sys.stderr)
                
                import os
                try:
                    os.unlink(tmp_path)
                except:
                    pass
                
                # Show each match for 15 seconds (150 * 0.1s), checking for quit
                for i in range(150):
                    if not self.running:
                        break
                    key = keyboard.get_key()
                    if key == "QUIT":
                        self.running = False
                        return
                    await asyncio.sleep(0.1)
    
    async def run(self, keyboard: AsyncKeyboardInput, mode: str = "demo"):
        """Run the football app in specified mode with instant loading feedback."""
        self.mode = mode
        self.running = True

        try:
            # Show loading screen IMMEDIATELY before any operations
            await show_loading_screen(self.client, "Football")
            await asyncio.sleep(0.5)

            if mode == "demo":
                await self.run_demo(keyboard)
            else:
                await self.run_live(keyboard)
        except KeyboardInterrupt:
            pass
        finally:
            self.running = False
