"""Weather app for iPIXEL display - 3-row forecast with icons and temps."""

import asyncio
import tempfile
import os
import json
from typing import Optional, Dict, Tuple, List
from PIL import Image

from .websocket_client import WebSocketDisplayClient
from .input_handler import AsyncKeyboardInput
from .display_utils import show_loading_screen, responsive_wait, run_subprocess_async, load_font_map


# Display dimensions
WIDTH = 64
HEIGHT = 20

# Vertical layout: date header + 3 weather rows (no gaps, 5px each)
DATE_ROW_Y = 0
ROW_Y_POSITIONS = [5, 10, 15]  # y positions for AM, PM, NT rows

# Four-column layout: time labels + 3 weather columns
# Layout: [A/P/N] | [Day1] | [Day2] | [Day3]
TIME_LABEL_X = 0      # Single letter A/P/N for time periods

# Divider positions (full height vertical lines)
DIVIDER0_X = 3        # After A/P/N time label (new!)
DIVIDER1_X = 22       # Between col 1 and 2
DIVIDER2_X = 42       # Between col 2 and 3

# Column positions (weather data columns)
COL1_X = 4            # Day 1: x=4-21  (18px)
COL2_X = 24           # Day 2: x=24-41 (18px)
COL3_X = 44           # Day 3: x=44-61 (18px)

# Within each column: icon then temp
COL_ICON_OFFSET = 0   # Icon at column start
COL_TEMP_OFFSET = 6   # Temp after icon (5px icon + 1px gap)

# Header positions - aligned with column data (after dividers)
HEADER1_X = 4         # Aligned with COL1_X (after DIVIDER0)
HEADER2_X = 24        # After DIVIDER1
HEADER3_X = 44        # After DIVIDER2

ICON_SIZE = 5

# Font configuration (3x5 bitmap font)
CHAR_WIDTH = 3
CHAR_HEIGHT = 5
CHAR_SPACING = 1

# Colors
BG_COLOR = (0, 0, 0)
LABEL_COLORS = {
    "morning": (255, 200, 100),   # Warm yellow/orange for morning
    "afternoon": (255, 255, 150), # Bright yellow for afternoon
    "night": (100, 150, 255),     # Cool blue for night
}
TEMP_COLOR = (255, 255, 255)      # White for temperature
DIVIDER_COLOR = (60, 60, 80)      # Subtle dark blue-gray divider

# Header colors for each day column
HEADER_COLORS = [
    (150, 220, 150),   # Day 1: Soft green
    (150, 180, 220),   # Day 2: Soft blue
    (220, 150, 180),   # Day 3: Soft pink
]

# 5x5 Weather icons (as bitmap arrays)
WEATHER_ICONS_5X5 = {
    "sun": [
        [0, 0, 1, 0, 0],
        [0, 1, 1, 1, 0],
        [1, 1, 1, 1, 1],
        [0, 1, 1, 1, 0],
        [0, 0, 1, 0, 0],
    ],
    "cloud": [
        [0, 1, 1, 1, 0],
        [1, 1, 1, 1, 1],
        [1, 1, 1, 1, 1],
        [0, 1, 1, 1, 0],
        [0, 0, 0, 0, 0],
    ],
    "rain": [
        [0, 1, 1, 1, 0],
        [1, 1, 1, 1, 1],
        [0, 0, 0, 0, 0],
        [1, 0, 1, 0, 1],
        [0, 1, 0, 1, 0],
    ],
    "snow": [
        [0, 1, 1, 1, 0],
        [1, 1, 1, 1, 1],
        [0, 0, 0, 0, 0],
        [1, 0, 1, 0, 1],
        [0, 1, 0, 1, 0],
    ],
    "thunder": [
        [0, 1, 1, 1, 0],
        [1, 1, 1, 1, 1],
        [0, 0, 1, 0, 0],
        [0, 1, 1, 0, 0],
        [0, 0, 1, 0, 0],
    ],
    "fog": [
        [1, 1, 1, 1, 1],
        [0, 0, 0, 0, 0],
        [1, 1, 1, 1, 1],
        [0, 0, 0, 0, 0],
        [1, 1, 1, 1, 1],
    ],
    "partly_cloudy": [
        [0, 0, 1, 1, 0],
        [0, 1, 1, 1, 1],
        [1, 1, 1, 1, 0],
        [1, 1, 1, 1, 1],
        [0, 0, 0, 0, 0],
    ],
}

# Icon colors by weather type
ICON_COLORS = {
    "sun": (255, 220, 50),        # Bright yellow
    "cloud": (180, 180, 180),     # Gray
    "rain": (80, 150, 255),       # Blue
    "snow": (255, 255, 255),      # White
    "thunder": (200, 100, 255),   # Purple
    "fog": (150, 150, 150),       # Light gray
    "partly_cloudy": (200, 200, 100),  # Muted yellow
}

# Degree symbol (2x3, smaller)
DEGREE_SYMBOL = [[1,1], [1,1], [0,0]]


class WeatherApp:
    """Displays 3-row weather forecast with icons and temperatures."""

    def __init__(self, client: WebSocketDisplayClient, verbose: bool = False):
        self.client = client
        self.verbose = verbose
        self.running = False
        self.font_map = load_font_map()

    async def get_weather_data(self) -> Optional[Dict]:
        """
        Fetch 3-day weather forecast data asynchronously.

        Returns:
            Dict with 'days' list (3 days of forecast data) and 'headers' list
            (day name + date strings like "SU 18"), or None on error.

        Note:
            Uses wttr.in API for real weather data. Falls back to mock data
            if the API is unavailable. Fetching is non-blocking to allow
            responsive quit handling.
        """
        try:
            # Non-blocking subprocess call - allows quit detection during fetch
            returncode, stdout, stderr = await run_subprocess_async(
                ["curl", "-s", "wttr.in/?format=j1"],
                timeout=10.0
            )
            if returncode == 0 and stdout:
                data = json.loads(stdout)
                return self._parse_wttr_data(data)
        except (json.JSONDecodeError, KeyError) as e:
            if self.verbose:
                print(f"[Weather] API error: {e}, using mock data")

        # Mock fallback data with 3 days
        from datetime import datetime, timedelta
        base = datetime.now()
        days_data = [
            {
                "morning": {"condition": "sun", "temperature": 8},
                "afternoon": {"condition": "partly_cloudy", "temperature": 14},
                "night": {"condition": "cloud", "temperature": 9},
            },
            {
                "morning": {"condition": "cloud", "temperature": 6},
                "afternoon": {"condition": "rain", "temperature": 11},
                "night": {"condition": "rain", "temperature": 7},
            },
            {
                "morning": {"condition": "rain", "temperature": 5},
                "afternoon": {"condition": "thunder", "temperature": 10},
                "night": {"condition": "snow", "temperature": 2},
            },
        ]
        headers = []
        for i in range(3):
            day = base + timedelta(days=i)
            day_abbrev = ["SU", "MO", "TU", "WE", "TH", "FR", "SA"][day.weekday()]
            # weekday() returns 0=Monday, but we want 0=Sunday style
            day_abbrev = day.strftime("%a").upper()[:2]
            headers.append(f"{day_abbrev}{day.strftime('%d')}")

        return {"days": days_data, "headers": headers}

    def _parse_wttr_data(self, data: Dict) -> Dict:
        """Parse wttr.in JSON response into 3-day forecast."""
        weather_days = data.get("weather", [])

        def parse_day(day_data: Dict) -> Dict:
            """Parse a single day's hourly data into morning/afternoon/night."""
            hourly = day_data.get("hourly", [])

            # wttr.in provides 8 3-hour slots: 0, 3, 6, 9, 12, 15, 18, 21
            # Morning: 6-9 (index 2), Afternoon: 12-15 (index 4), Night: 21 (index 7)
            def get_slot(index: int) -> Dict:
                if index < len(hourly):
                    slot = hourly[index]
                    condition = self._map_weather_code(slot.get("weatherCode", ""))
                    temp = int(slot.get("tempC", 0))
                    return {"condition": condition, "temperature": temp}
                return {"condition": "cloud", "temperature": 0}

            return {
                "morning": get_slot(2),    # 6 AM slot
                "afternoon": get_slot(4),  # 12 PM slot
                "night": get_slot(7),      # 9 PM slot
            }

        def get_header(day_data: Dict) -> str:
            """Create header string like 'SU18' from date."""
            from datetime import datetime
            date_str = day_data.get("date", "")
            if date_str:
                try:
                    dt = datetime.strptime(date_str, "%Y-%m-%d")
                    day_abbrev = dt.strftime("%a").upper()[:2]
                    return f"{day_abbrev}{dt.strftime('%d')}"
                except ValueError:
                    pass
            return ""

        # Parse up to 3 days
        days = []
        headers = []
        for i in range(min(3, len(weather_days))):
            days.append(parse_day(weather_days[i]))
            headers.append(get_header(weather_days[i]))

        # Pad with empty data if less than 3 days
        while len(days) < 3:
            days.append({})
            headers.append("")

        return {"days": days, "headers": headers}

    def _map_weather_code(self, code: str) -> str:
        """Map wttr.in weather codes to our icon names."""
        code = str(code)
        # wttr.in WWO codes: https://www.worldweatheronline.com/developer/api/docs/weather-icons.aspx
        code_map = {
            "113": "sun",           # Sunny/Clear
            "116": "partly_cloudy", # Partly cloudy
            "119": "cloud",         # Cloudy
            "122": "cloud",         # Overcast
            "143": "fog",           # Mist
            "176": "rain",          # Patchy rain
            "179": "snow",          # Patchy snow
            "182": "rain",          # Patchy sleet
            "185": "rain",          # Patchy freezing drizzle
            "200": "thunder",       # Thundery outbreaks
            "227": "snow",          # Blowing snow
            "230": "snow",          # Blizzard
            "248": "fog",           # Fog
            "260": "fog",           # Freezing fog
            "263": "rain",          # Light drizzle
            "266": "rain",          # Light drizzle
            "281": "rain",          # Freezing drizzle
            "284": "rain",          # Heavy freezing drizzle
            "293": "rain",          # Light rain
            "296": "rain",          # Light rain
            "299": "rain",          # Moderate rain
            "302": "rain",          # Moderate rain
            "305": "rain",          # Heavy rain
            "308": "rain",          # Heavy rain
            "311": "rain",          # Light freezing rain
            "314": "rain",          # Moderate/heavy freezing rain
            "317": "rain",          # Light sleet
            "320": "rain",          # Moderate/heavy sleet
            "323": "snow",          # Light snow
            "326": "snow",          # Light snow
            "329": "snow",          # Moderate snow
            "332": "snow",          # Moderate snow
            "335": "snow",          # Heavy snow
            "338": "snow",          # Heavy snow
            "350": "rain",          # Ice pellets
            "353": "rain",          # Light rain shower
            "356": "rain",          # Moderate/heavy rain shower
            "359": "rain",          # Torrential rain
            "362": "rain",          # Light sleet shower
            "365": "rain",          # Moderate/heavy sleet shower
            "368": "snow",          # Light snow shower
            "371": "snow",          # Moderate/heavy snow shower
            "374": "rain",          # Light ice pellet shower
            "377": "rain",          # Moderate/heavy ice pellet shower
            "386": "thunder",       # Light thundery rain
            "389": "thunder",       # Moderate/heavy thundery rain
            "392": "thunder",       # Light thundery snow
            "395": "thunder",       # Moderate/heavy thundery snow
        }
        return code_map.get(code, "cloud")

    def _render_text(self, pixels, text: str, x: int, y: int, color: Tuple[int, int, int]):
        """Render text using shared bitmap font onto pixel array."""
        current_x = x
        for char in text.upper():
            if char not in self.font_map:
                continue
            bitmap = self.font_map[char]
            for row_idx, row in enumerate(bitmap):
                for col_idx, pixel in enumerate(row):
                    if pixel:
                        px, py = current_x + col_idx, y + row_idx
                        if 0 <= px < WIDTH and 0 <= py < HEIGHT:
                            pixels[px, py] = color
            current_x += CHAR_WIDTH + CHAR_SPACING
        return current_x

    def _render_icon(self, pixels, icon_name: str, x: int, y: int):
        """Render 5x5 weather icon onto pixel array."""
        icon = WEATHER_ICONS_5X5.get(icon_name, WEATHER_ICONS_5X5["cloud"])
        color = ICON_COLORS.get(icon_name, ICON_COLORS["cloud"])

        for row_idx, row in enumerate(icon):
            for col_idx, pixel in enumerate(row):
                if pixel:
                    px, py = x + col_idx, y + row_idx
                    if 0 <= px < WIDTH and 0 <= py < HEIGHT:
                        pixels[px, py] = color

    def _render_temperature(self, pixels, temp: int, x: int, y: int, color: Tuple[int, int, int]):
        """Render temperature with degree symbol."""
        temp_str = str(temp)
        end_x = self._render_text(pixels, temp_str, x, y, color)

        # Draw small degree symbol (2x2 circle)
        for row_idx, row in enumerate(DEGREE_SYMBOL):
            for col_idx, pixel in enumerate(row):
                if pixel:
                    px, py = end_x + col_idx, y + row_idx
                    if 0 <= px < WIDTH and 0 <= py < HEIGHT:
                        pixels[px, py] = color

    def _render_row(self, pixels, period: str, day_data: List[Dict], row_y: int):
        """Render a single forecast row with 3 day columns."""
        # Single-letter time label on the left
        label = {"morning": "A", "afternoon": "P", "night": "N"}[period]
        label_color = LABEL_COLORS[period]
        self._render_text(pixels, label, TIME_LABEL_X, row_y, label_color)

        # Render each day's data in its column
        col_positions = [COL1_X, COL2_X, COL3_X]
        for i, (col_x, data) in enumerate(zip(col_positions, day_data)):
            self._render_icon(pixels, data["condition"], col_x + COL_ICON_OFFSET, row_y)
            self._render_temperature(pixels, data["temperature"], col_x + COL_TEMP_OFFSET, row_y, TEMP_COLOR)

    def _render_dividers(self, pixels):
        """Render vertical divider lines separating time labels and columns."""
        for y in range(HEIGHT):
            pixels[DIVIDER0_X, y] = DIVIDER_COLOR  # After A/P/N time labels
            pixels[DIVIDER1_X, y] = DIVIDER_COLOR  # Between col 1 and 2
            pixels[DIVIDER2_X, y] = DIVIDER_COLOR  # Between col 2 and 3

    def _render_headers(self, pixels, headers: List[str]):
        """Render day name + date headers (e.g., 'SU 18', 'MO 19', 'TU 20')."""
        header_positions = [HEADER1_X, HEADER2_X, HEADER3_X]
        for i, (x, header) in enumerate(zip(header_positions, headers)):
            color = HEADER_COLORS[i % len(HEADER_COLORS)]
            self._render_text(pixels, header, x, DATE_ROW_Y, color)

    def create_weather_image(self, forecast: Dict) -> Image.Image:
        """
        Create weather display image with 3-day forecast.

        Args:
            forecast: Dict with 'days' list containing 3 days of forecast data,
                      and 'headers' list with day name + date strings

        Returns:
            PIL Image with weather visualization
        """
        img = Image.new('RGB', (WIDTH, HEIGHT), color=BG_COLOR)
        pixels = img.load()

        days = forecast.get("days", [{}, {}, {}])
        headers = forecast.get("headers", ["", "", ""])

        # Render divider lines
        self._render_dividers(pixels)

        # Render headers (day name + date)
        self._render_headers(pixels, headers)

        # Render each weather row
        periods = ["morning", "afternoon", "night"]
        for i, period in enumerate(periods):
            day_data = [
                day.get(period, {"condition": "cloud", "temperature": 0})
                for day in days
            ]
            self._render_row(pixels, period, day_data, ROW_Y_POSITIONS[i])

        return img
    
    async def display_once(
        self,
        weather_data: Optional[Dict] = None,
        keyboard: Optional[AsyncKeyboardInput] = None,
        duration: int = 30,
        interrupt_check = None
    ) -> int:
        """
        Display weather forecast once.

        Args:
            weather_data: Dict with 'morning', 'afternoon', 'night' forecast data.
                          If None, fetches fresh data from API.
            keyboard: Optional keyboard input handler
            duration: Display duration in seconds
            interrupt_check: Optional callable that returns True if should interrupt

        Returns:
            Actual duration displayed in seconds
        """
        if weather_data is None:
            weather_data = await self.get_weather_data()

        if not weather_data:
            # Show error state
            await self.client.send_text(
                "Weather N/A",
                animation=0,
                speed=0,
                font="CUSONG",
                color="ff0000"
            )
            await asyncio.sleep(duration)
            return duration

        if self.verbose:
            headers = weather_data.get("headers", [])
            days = weather_data.get("days", [])
            for i, (header, day) in enumerate(zip(headers, days)):
                for period in ["morning", "afternoon", "night"]:
                    if period in day:
                        data = day[period]
                        print(f"[Weather] {header} {period}: {data['condition']}, {data['temperature']}°C")

        # Create and display weather image
        img = self.create_weather_image(weather_data)

        with tempfile.NamedTemporaryFile(suffix=".bmp", delete=False) as tmp:
            img.save(tmp.name, format="BMP")
            tmp_path = tmp.name

        try:
            await self.client.send_image(tmp_path)
        finally:
            os.unlink(tmp_path)

        # Hold display for duration with ultra-responsive quit checking (50ms polling)
        completed = await responsive_wait(
            keyboard=keyboard,
            duration=duration,
            running_flag=self
        )

        # Check interrupt_check if provided
        if interrupt_check and interrupt_check():
            return duration

        return duration
    
    async def run(self, keyboard: AsyncKeyboardInput):
        """Main run loop - continuously display weather with instant loading feedback."""
        self.running = True

        try:
            # Show loading screen IMMEDIATELY before any data fetch
            await show_loading_screen(self.client, "Weather")

            while self.running:
                await self.display_once(keyboard=keyboard)

                # Check for quit
                if keyboard.get_key() == 'QUIT':
                    self.running = False
                    return

                # Brief pause before refresh
                await asyncio.sleep(2)

        except KeyboardInterrupt:
            pass
        finally:
            self.running = False
