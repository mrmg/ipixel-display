import requests
import json
import os
from datetime import datetime, timedelta, timezone
from typing import List, Dict, Optional, Any
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file
# Try current directory first, then package directory
current_loaded = load_dotenv()
if not current_loaded:
    # If no .env in current dir, try the package directory
    # Path: src/football_data/api.py -> src/football_data -> src -> football_data
    package_dir = Path(__file__).parent.parent.parent
    load_dotenv(package_dir / ".env")

CACHE_DIR = Path.home() / ".cache" / "football-data"
CACHE_FILE = CACHE_DIR / "matches.json"
CACHE_MAX_AGE_SECONDS = 5 * 60  # 5 minutes

# API configuration
API_BASE_URL = "https://api.football-data.org/v4"
API_TOKEN = os.getenv("FOOTBALL_DATA_API_TOKEN", "")

def _get_cache_key(competition_id: str, date_from: Optional[str] = None, date_to: Optional[str] = None) -> str:
    """Generate cache key for API requests."""
    key = f"comp_{competition_id}"
    if date_from:
        key += f"_from_{date_from}"
    if date_to:
        key += f"_to_{date_to}"
    return key

def _load_cache() -> Dict:
    if not CACHE_FILE.exists():
        return {}
    try:
        with open(CACHE_FILE, 'r') as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError):
        return {}

def _save_cache(cache: Dict):
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    with open(CACHE_FILE, 'w') as f:
        json.dump(cache, f)

def _get_cached(cache_key: str) -> Optional[List[Dict]]:
    cache = _load_cache()
    if cache_key not in cache:
        return None
    entry = cache[cache_key]
    cached_time = datetime.fromisoformat(entry.get("timestamp", ""))
    if (datetime.now() - cached_time).total_seconds() > CACHE_MAX_AGE_SECONDS:
        return None
    return entry.get("data")

def _set_cached(cache_key: str, data: List[Dict]):
    cache = _load_cache()
    cache[cache_key] = {
        "timestamp": datetime.now().isoformat(),
        "data": data
    }
    _save_cache(cache)

def _get_headers() -> Dict[str, str]:
    """Get headers for API requests."""
    headers = {}
    if API_TOKEN:
        headers["X-Auth-Token"] = API_TOKEN
    return headers

def get_competition_name(competition_id: str, timeout: int = 5) -> Optional[str]:
    """
    Get the full competition name from a competition ID.
    
    Args:
        competition_id: Competition ID (e.g., 'PL' for Premier League)
        timeout: Request timeout in seconds
    
    Returns:
        Competition name string, or None if not found
    
    Example:
        >>> get_competition_name('PL')
        'Premier League'
    """
    try:
        url = f"{API_BASE_URL}/competitions/{competition_id}"
        response = requests.get(url, headers=_get_headers(), timeout=timeout)
        response.raise_for_status()
        data = response.json()
        return data.get("name", "")
    except Exception:
        return None

def fetch_competitions(timeout: int = 10) -> Optional[List[Dict[str, Any]]]:
    """
    Fetch available competitions.

    Returns:
        List of competition dictionaries, or None if request fails
    """
    try:
        url = f"{API_BASE_URL}/competitions"
        response = requests.get(url, headers=_get_headers(), timeout=timeout)
        response.raise_for_status()
        data = response.json()
        return data.get("competitions", [])
    except Exception as e:
        print(f"Debug: Competitions API failed: {e}", file=__import__("sys").stderr)
        return None

def fetch_matches(
    competition_id: str,
    num_matches: int = 10,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    status: Optional[str] = None,
    timeout: int = 10,
    force_refresh: bool = False
) -> Optional[List[Dict[str, Any]]]:
    """
    Fetch football matches for a competition.

    Args:
        competition_id: Competition ID (e.g., 'PL', 'BL1', 'CL')
        num_matches: Number of matches to fetch
        date_from: Start date (YYYY-MM-DD)
        date_to: End date (YYYY-MM-DD)
        status: Match status filter (SCHEDULED, LIVE, IN_PLAY, PAUSED, FINISHED, etc.)
        timeout: Request timeout in seconds
        force_refresh: Bypass cache and fetch fresh data

    Returns:
        List of match dictionaries, or None if request fails
    """
    cache_key = _get_cache_key(competition_id, date_from, date_to)
    if not force_refresh:
        cached = _get_cached(cache_key)
        if cached:
            return cached[:num_matches]
    
    try:
        url = f"{API_BASE_URL}/competitions/{competition_id}/matches"
        params = {}
        if date_from:
            params["dateFrom"] = date_from
        if date_to:
            params["dateTo"] = date_to
        if status:
            params["status"] = status
        
        response = requests.get(url, headers=_get_headers(), params=params, timeout=timeout)
        response.raise_for_status()
        data = response.json()
        
        matches = data.get("matches", [])
        processed_matches = []
        
        for match in matches:
            utc_date = str(match.get("utcDate", "") or "")
            last_updated = str(match.get("lastUpdated", "") or "")
            assert isinstance(utc_date, str)
            home_team = match.get("homeTeam", {})
            away_team = match.get("awayTeam", {})
            score = match.get("score", {})
            
            try:
                if utc_date:
                    match_datetime = datetime.fromisoformat(utc_date.replace('Z', '+00:00'))
                    match_date = match_datetime.strftime("%Y-%m-%d")
                    match_time = match_datetime.strftime("%H:%M")
                else:
                    match_date = ""
                    match_time = ""
            except:
                match_date = ""
                match_time = ""
            
            full_time = score.get("fullTime", {})
            home_score = full_time.get("home")
            away_score = full_time.get("away")
            
            match_status = match.get("status", "UNKNOWN") or "UNKNOWN"
            status_display = match_status.replace("_", " ").title()
            current_minute = match.get("minute")
            
            if match_status == "IN_PLAY":
                status_display = "Live"
                if not current_minute and utc_date:
                    current_minute = _estimate_match_minute(utc_date, last_updated)
            elif match_status == "FINISHED":
                if home_score is not None and away_score is not None:
                    status_display = f"FT {home_score}-{away_score}"
                else:
                    status_display = "Finished"
            elif match_status == "SCHEDULED":
                status_display = match_time
            
            last_scorer = ""
            last_minute = ""

            processed_match = {
                "id": match.get("id"),
                "date": match_date,
                "time": match_time,
                "status": match_status,
                "status_display": status_display,
                "home_team": home_team.get("name", ""),
                "away_team": away_team.get("name", ""),
                "home_team_short": home_team.get("shortName", "")[:14],
                "away_team_short": away_team.get("shortName", "")[:14],
                "home_score": home_score,
                "away_score": away_score,
                "competition": match.get("competition", {}).get("name", ""),
                "matchday": match.get("matchday"),
                "stage": match.get("stage", ""),
                "group": match.get("group", ""),
                "last_scorer": last_scorer,
                "last_minute": last_minute,
                "minute": current_minute,
            }
            
            processed_matches.append(processed_match)
        
        if processed_matches:
            _set_cached(cache_key, processed_matches)
        
        return processed_matches[:num_matches]
    
    except Exception as e:
        print(f"Error fetching matches: {e}", file=__import__("sys").stderr)
        return None

def fetch_raw_matches(
    competition_id: str,
    timeout: int = 10
) -> Optional[Dict[str, Any]]:
    """
    Fetch raw API response without processing.
    
    Useful for debugging or when you need access to all API fields.
    
    Args:
        competition_id: Competition ID
        timeout: Request timeout in seconds
    
    Returns:
        Raw JSON response from API, or None if request fails
    """
    try:
        url = f"{API_BASE_URL}/competitions/{competition_id}/matches"
        response = requests.get(url, headers=_get_headers(), timeout=timeout)
        response.raise_for_status()
        return response.json()
    except Exception:
        return None
def _estimate_match_minute(utc_date: str, last_updated: str) -> Optional[int]:
    try:
        if not last_updated:
            return None
        
        match_start_dt = datetime.fromisoformat(utc_date.replace('Z', '+00:00'))
        current_time_utc = datetime.now(timezone.utc)
        wall_clock_minutes = int((current_time_utc - match_start_dt).total_seconds() / 60)
        
        halftime_duration_minutes = 15
        if wall_clock_minutes > 45:
            actual_match_minute = wall_clock_minutes - halftime_duration_minutes
        else:
            actual_match_minute = wall_clock_minutes
        
        return max(0, actual_match_minute)
    except:
        return None

def fetch_live_matches(timeout: int = 10) -> Optional[List[Dict[str, Any]]]:
    url = f"{API_BASE_URL}/matches?status=IN_PLAY"
    try:
        response = requests.get(url, headers=_get_headers(), timeout=timeout)
        response.raise_for_status()
        data = response.json()
        
        matches = data.get("matches", [])
        processed_matches = []
        
        for match in matches:
            utc_date = str(match.get("utcDate", "") or "")
            last_updated = str(match.get("lastUpdated", "") or "")
            home_team = match.get("homeTeam", {})
            away_team = match.get("awayTeam", {})
            score = match.get("score", {})
            full_time = score.get("fullTime", {})
            home_score = full_time.get("home")
            away_score = full_time.get("away")
            
            try:
                if utc_date:
                    match_datetime = datetime.fromisoformat(utc_date.replace('Z', '+00:00'))
                    match_time = match_datetime.strftime("%H:%M")
                else:
                    match_time = ""
            except:
                match_time = ""
            
            current_minute = match.get("minute")
            if not current_minute:
                current_minute = _estimate_match_minute(utc_date, last_updated)
            
            processed_match = {
                "id": match.get("id"),
                "time": match_time,
                "home_team": home_team.get("name", ""),
                "away_team": away_team.get("name", ""),
                "home_team_short": home_team.get("shortName", "")[:14],
                "away_team_short": away_team.get("shortName", "")[:14],
                "home_score": home_score,
                "away_score": away_score,
                "competition": match.get("competition", {}).get("name", ""),
                "minute": current_minute,
            }
            processed_matches.append(processed_match)
        
        return processed_matches
    except Exception as e:
        print(f"Error fetching live matches: {e}", file=__import__("sys").stderr)
        return None

def fetch_match_by_id(match_id: int, timeout: int = 10) -> Optional[Dict[str, Any]]:
    url = f"{API_BASE_URL}/matches/{match_id}"
    try:
        response = requests.get(url, headers=_get_headers(), timeout=timeout)
        response.raise_for_status()
        match = response.json()
        
        utc_date = str(match.get("utcDate", "") or "")
        last_updated = str(match.get("lastUpdated", "") or "")
        home_team = match.get("homeTeam", {})
        away_team = match.get("awayTeam", {})
        score = match.get("score", {})
        full_time = score.get("fullTime", {})
        home_score = full_time.get("home")
        away_score = full_time.get("away")
        
        try:
            if utc_date:
                match_datetime = datetime.fromisoformat(utc_date.replace('Z', '+00:00'))
                match_date = match_datetime.strftime("%Y-%m-%d")
                match_time = match_datetime.strftime("%H:%M")
            else:
                match_date = ""
                match_time = ""
        except:
            match_date = ""
            match_time = ""
        
        match_status = match.get("status", "UNKNOWN") or "UNKNOWN"
        
        current_minute = match.get("minute")
        if not current_minute and match_status == "IN_PLAY" and utc_date:
            current_minute = _estimate_match_minute(utc_date, last_updated)
        
        goals = match.get("goals", [])
        last_scorer = ""
        last_minute = ""
        if goals:
            sorted_goals = sorted(goals, key=lambda g: g.get("minute", 0))
            last_goal = sorted_goals[-1] if sorted_goals else None
            if last_goal:
                last_scorer = last_goal.get("scorer", {}).get("name", "")
                last_minute = str(last_goal.get("minute", ""))
        
        return {
            "id": match.get("id"),
            "date": match_date,
            "time": match_time,
            "status": match_status,
            "home_team": home_team.get("name", ""),
            "away_team": away_team.get("name", ""),
            "home_team_short": home_team.get("shortName", "")[:14],
            "away_team_short": away_team.get("shortName", "")[:14],
            "home_score": home_score,
            "away_score": away_score,
            "competition": match.get("competition", {}).get("name", ""),
            "minute": current_minute,
            "last_scorer": last_scorer,
            "last_minute": last_minute,
        }
    except Exception as e:
        print(f"Error fetching match {match_id}: {e}", file=__import__("sys").stderr)
        return None
