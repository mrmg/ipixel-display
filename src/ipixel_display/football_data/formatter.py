import re
from typing import Dict, Any, List, Optional

class TemplateFormatter:
    VARIABLE_PATTERN = re.compile(r"\{\{([a-zA-Z0-9_.]+)\}\}")

    def __init__(self, template: str):
        self.template = template

    def format(self, data: Dict[str, Any]) -> str:
        def replace_var(match):
            var_name = match.group(1)
            value = self._get_nested_value(data, var_name)
            return str(value) if value is not None else ""
        return self.VARIABLE_PATTERN.sub(replace_var, self.template)

    def _get_nested_value(self, data: Dict[str, Any], key: str) -> Any:
        keys = key.split('.')
        value: Any = data
        for k in keys:
            if isinstance(value, dict):
                value = value.get(k)
            elif isinstance(value, list):
                try:
                    idx = int(k)
                    value = value[idx] if 0 <= idx < len(value) else None
                except (ValueError, IndexError):
                    value = None
            else:
                value = None
            if value is None:
                break
        return value

# Team color mapping (primary kit colors)
TEAM_COLORS = {
    # Premier League
    "Arsenal": "red",
    "Aston Villa": "purple",
    "Bournemouth": "red",
    "Brentford": "red",
    "Brighton": "blue",
    "Burnley": "purple",
    "Chelsea": "blue",
    "Crystal Palace": "blue",
    "Everton": "blue",
    "Fulham": "white",
    "Liverpool": "red",
    "Luton Town": "orange",
    "Manchester City": "blue",
    "Manchester United": "red",
    "Newcastle United": "black",
    "Nottingham Forest": "red",
    "Sheffield United": "red",
    "Tottenham Hotspur": "white",
    "Wolverhampton Wanderers": "gold",
    "Southampton": "red",
    "West Ham United": "purple",
    "Ipswich Town": "blue",

    # Bundesliga
    "Bayern Munich": "red",
    "Borussia Dortmund": "yellow",
    "RB Leipzig": "red",
    "Bayer Leverkusen": "red",
    "Borussia Mönchengladbach": "black",
    "Eintracht Frankfurt": "red",
    "VfL Wolfsburg": "green",
    "Werder Bremen": "green",
    "FC Augsburg": "red",
    "TSG Hoffenheim": "blue",

    # La Liga
    "Real Madrid": "white",
    "Barcelona": "blue",
    "Atletico Madrid": "red",
    "Sevilla": "red",
    "Valencia": "white",
    "Villarreal": "yellow",
    "Real Sociedad": "blue",
    "Real Betis": "green",
    "Athletic Bilbao": "red",
    "Celta Vigo": "blue",

    # Serie A
    "Juventus": "black",
    "AC Milan": "red",
    "Inter Milan": "blue",
    "Napoli": "blue",
    "Roma": "red",
    "Lazio": "blue",
    "Atalanta": "blue",
    "Fiorentina": "purple",
    "Torino": "red",
    "Bologna": "red",

    # Ligue 1
    "Paris Saint-Germain": "blue",
    "Marseille": "blue",
    "Lyon": "white",
    "Monaco": "red",
    "Lille": "red",
    "Nice": "red",
    "Lens": "red",
    "Rennes": "red",
    "Toulouse": "purple",
    "Reims": "red",
}

def _get_team_color(team_name: str) -> str:
    """Get the primary color for a team."""
    # Try exact match first
    if team_name in TEAM_COLORS:
        return TEAM_COLORS[team_name]

    # Try partial matches for common variations
    for team, color in TEAM_COLORS.items():
        if team.lower() in team_name.lower() or team_name.lower() in team.lower():
            return color

    return "white"  # Default fallback

def _enhance_match(match: Dict[str, Any]) -> Dict[str, Any]:
    """Enhance match data with additional display fields."""
    data = match.copy()

    # Add score display
    home_score = data.get("home_score")
    away_score = data.get("away_score")

    if home_score is not None and away_score is not None:
        data["score_display"] = f"{home_score}-{away_score}"
    else:
        data["score_display"] = ""

    # Add status color coding
    status = str(data.get("status", "")).lower()
    if status in ["in_play", "live"]:
        data["status_color"] = "green"
    elif status == "finished":
        data["status_color"] = "white"
    elif status == "scheduled":
        data["status_color"] = "amber"
    else:
        data["status_color"] = "red"

    # Add team name abbreviations for narrow displays
    home_team = data.get("home_team", "")
    away_team = data.get("away_team", "")

    # Use API shortName if available, otherwise create short version
    api_home_short = data.get("home_team_short", "")
    api_away_short = data.get("away_team_short", "")

    if api_home_short:
        data["home_team_short"] = api_home_short
    else:
        data["home_team_short"] = home_team.replace(" FC", "").replace("FC ", "")[:14]

    if api_away_short:
        data["away_team_short"] = api_away_short
    else:
        data["away_team_short"] = away_team.replace(" FC", "").replace("FC ", "")[:14]

    # Add long team names capped at 16 characters
    data["home_team_long"] = home_team[:16]
    data["away_team_long"] = away_team[:16]

    # Add medium team names capped at 10 characters (using API shortName if available)
    api_home_short = data.get("home_team_short", "")
    api_away_short = data.get("away_team_short", "")

    data["home_team_medium"] = api_home_short[:14] if api_home_short else home_team[:14]
    data["away_team_medium"] = api_away_short[:14] if api_away_short else away_team[:14]

    # Format scores as two digits
    home_score = data.get("home_score")
    away_score = data.get("away_score")
    data["home_score_2d"] = f"{home_score or 0:02d}" if home_score is not None else "00"
    data["away_score_2d"] = f"{away_score or 0:02d}" if away_score is not None else "00"

    match_status = str(data.get("status", "")).upper()
    if match_status == "FINISHED":
        data["minute_00"] = "FT"
    else:
        minute = data.get("minute")
        if minute is not None and isinstance(minute, int):
            data["minute_00"] = f"{minute:02d}:00"
        else:
            data["minute_00"] = "00:00"

    # Format last scorer as 00ScorerName (capped at 10 chars)
    last_scorer = data.get("last_scorer", "")
    if last_scorer:
        data["last_scorer_00"] = f"00{last_scorer[:10]}"
    else:
        data["last_scorer_00"] = ""

    # Add team colors
    data["home_team_color"] = _get_team_color(home_team)
    data["away_team_color"] = _get_team_color(away_team)

    return data

def format_match(match: Dict[str, Any], template: str) -> str:
    """Format a single match using a template."""
    enhanced = _enhance_match(match)
    return TemplateFormatter(template).format(enhanced)

def format_matches(matches: List[Dict[str, Any]], template: str, separator: str = "\n") -> str:
    """Format multiple matches using a template."""
    return separator.join(format_match(m, template) for m in matches)

# Legacy LED display formats
def format_led_match(match: Dict[str, Any]) -> str:
    """Format a match for LED display."""
    enhanced = _enhance_match(match)
    home_short = enhanced.get("home_team_short", "")
    away_short = enhanced.get("away_team_short", "")
    score = enhanced.get("score_display", "")
    status = enhanced.get("status_display", "")

    if score:
        return f"[{enhanced.get('status_color', 'white')}] {home_short} {score} {away_short} [/{enhanced.get('status_color', 'white')}]"
    else:
        return f"[amber] {home_short} vs {away_short} - {status} [/amber]"

def format_led_matches(matches: List[Dict[str, Any]], max_matches: int = 3) -> str:
    """Format multiple matches for LED display."""
    formatted_matches = []
    for match in matches[:max_matches]:
        formatted_matches.append(format_led_match(match))
    return "\n".join(formatted_matches)

# Predefined templates
TEMPLATES = {
    "simple": "{{home_team}} vs {{away_team}} - {{status_display}}",
    "score": "{{home_team}} {{score_display}} {{away_team}}",
    "compact": "{{home_team_short}} {{score_display}} {{away_team_short}}",
    "status": "{{home_team}} vs {{away_team}} - {{status_display}}",
    "full": "{{date}} {{time}}: {{home_team}} vs {{away_team}} - {{status_display}}",
    "led-3line": "{{home_team}}\n{{score_display}} {{status_display}}\n{{away_team}}",
    "led-colored": "{{home_team}}\n[{{status_color}}]{{score_display}} {{status_display}}[/{{status_color}}]\n{{away_team}}",
    "led-compact": "{{home_team_short}} {{score_display}} {{away_team_short}}\n{{status_display}}",
    "led-scoreboard": "[left][{{home_team_color}}]{{home_team_medium}}[/{{home_team_color}}][/left][right][amber]{{home_score_2d}}[/amber][/right]\n[left][{{away_team_color}}]{{away_team_medium}}[/{{away_team_color}}][/left][right][amber]{{away_score_2d}}[/amber][/right]\n[left][amber]{{minute_00}}[/amber][/left]{{last_scorer_00}}",
    "simple-scoreboard": "{{away_team_short}} {{home_score_2d}}-{{away_score_2d}} {{away_team_short}}\n{{minute_00}} {{last_scorer}}",
    "sketchybar": "{{home_team_short}} vs {{away_team_short}} ({{status_display}})",
    "sketchybar-long": "{{home_team}} vs {{away_team}} ({{status_display}})",
}

def get_predefined_template(name: str) -> Optional[str]:
    """Get a predefined template by name."""
    return TEMPLATES.get(name)

def load_template_file(path: str) -> str:
    """Load a template from a file."""
    with open(path, 'r') as f:
        return f.read().strip()