import requests
import json
import os
from datetime import datetime
from typing import List, Dict, Optional, Any
from pathlib import Path

CACHE_DIR = Path.home() / ".cache" / "train-times"
CACHE_FILE = CACHE_DIR / "departures.json"
CACHE_MAX_AGE_SECONDS = 15 * 60  # 15 minutes


def _get_cache_key(from_station: str, to_station: str) -> str:
    return f"{from_station.upper()}_{to_station.upper()}"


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


def _get_cached(from_station: str, to_station: str) -> Optional[List[Dict]]:
    cache = _load_cache()
    key = _get_cache_key(from_station, to_station)
    if key not in cache:
        return None
    entry = cache[key]
    cached_time = datetime.fromisoformat(entry.get("timestamp", ""))
    if (datetime.now() - cached_time).total_seconds() > CACHE_MAX_AGE_SECONDS:
        return None
    return entry.get("data")


def _set_cached(from_station: str, to_station: str, data: List[Dict]):
    cache = _load_cache()
    key = _get_cache_key(from_station, to_station)
    cache[key] = {
        "timestamp": datetime.now().isoformat(),
        "data": data
    }
    _save_cache(cache)


def _time_after(time_str: str, filter_time: str) -> bool:
    try:
        t = datetime.strptime(time_str, "%H:%M").time()
        f = datetime.strptime(filter_time, "%H:%M").time()
        return t >= f
    except:
        return True


def get_station_name(crs_code: str, timeout: int = 5) -> Optional[str]:
    """
    Get the full station name from a CRS (Computer Reservation System) code.
    
    Args:
        crs_code: 3-letter UK station code (e.g., 'PAD' for Paddington)
        timeout: Request timeout in seconds
    
    Returns:
        Station name string, or None if not found
    
    Example:
        >>> get_station_name('PAD')
        'London Paddington'
    """
    try:
        url = f"https://mobicianrail.azurewebsites.net/crs/{crs_code}"
        response = requests.get(url, timeout=timeout)
        response.raise_for_status()
        data = response.json()
        
        for station in data:
            if station.get("crsCode", "").upper() == crs_code.upper():
                return station.get("stationName", "")
        
        return None
    except Exception:
        return None


def fetch_departures(
    from_station: str,
    to_station: str,
    num_services: int = 10,
    after_time: Optional[str] = None,
    timeout: int = 10,
    force_refresh: bool = False
) -> Optional[List[Dict[str, Any]]]:
    if not force_refresh:
        cached = _get_cached(from_station, to_station)
        if cached:
            result = cached[:num_services]
            if after_time:
                result = [d for d in result if _time_after(d.get("std", ""), after_time)]
            return result if result else None
    
    origin_name = get_station_name(from_station)
    user_to_station = to_station.upper()
    user_to_name = get_station_name(to_station)
    
    try:
        url = f"https://mobicianrail.azurewebsites.net/departures/{from_station}/to/{to_station}"
        params = {"numRows": 10, "expand": "true"}
        
        response = requests.get(url, params=params, timeout=timeout)
        response.raise_for_status()
        data = response.json()
        
        all_departures = []
        train_services = data.get("trainServices", [])
        
        for service in train_services:
            std = service.get("std", "")
            etd = service.get("etd", "On time")
            destination_list = service.get("destination", [])
            train_destination = destination_list[0].get("locationName", "") if destination_list else ""
            train_destination_code = destination_list[0].get("crs", "") if destination_list else ""
            platform = service.get("platform", "")
            operator = service.get("operator", "")
            is_cancelled = service.get("isCancelled", False)
            
            delay_minutes = 0
            delay_time = ""
            status = "On time"
            status_short = "On time"
            
            if is_cancelled:
                status = "Cancelled"
                status_short = "Cancelled"
            elif etd != "On time" and etd != "Cancelled":
                try:
                    std_time = datetime.strptime(std, "%H:%M")
                    etd_time = datetime.strptime(etd, "%H:%M")
                    delay_minutes = int((etd_time - std_time).total_seconds() / 60)
                    if delay_minutes < 0:
                        delay_minutes += 24 * 60
                    if delay_minutes > 0:
                        status = f"Delayed by {delay_minutes} min"
                        status_short = f"Exp: {etd}"
                except Exception:
                    pass
            
            calling_at = []
            calling_points = []
            subsequent_calling_points = service.get("subsequentCallingPoints", [])
            if subsequent_calling_points:
                calling_point_list = subsequent_calling_points[0].get("callingPoint", [])
                for cp in calling_point_list:
                    location_name = cp.get("locationName", "")
                    calling_at.append(location_name)
                    calling_points.append({
                        "locationName": location_name,
                        "st": cp.get("st", ""),
                        "et": cp.get("et", ""),
                    })
            
            departure = {
                "std": std,
                "etd": etd,
                "origin": origin_name or from_station.upper(),
                "origin_code": from_station.upper(),
                "to": user_to_name or user_to_station,
                "to_code": user_to_station,
                "destination": train_destination,
                "destination_code": train_destination_code,
                "platform": platform,
                "operator": operator,
                "is_cancelled": is_cancelled,
                "delay_minutes": delay_minutes,
                "status": status,
                "status_short": status_short,
                "calling_at": calling_at,
                "calling_points": calling_points,
            }
            all_departures.append(departure)
        
        if all_departures:
            _set_cached(from_station, to_station, all_departures)
        
        result = all_departures
        if after_time:
            result = [d for d in result if _time_after(d.get("std", ""), after_time)]
        result = result[:num_services]
        
        return result if result else None
    
    except Exception:
        return None


def fetch_raw_departures(
    from_station: str,
    to_station: str,
    timeout: int = 10
) -> Optional[Dict[str, Any]]:
    """
    Fetch raw API response without processing.
    
    Useful for debugging or when you need access to all API fields.
    
    Args:
        from_station: Departure station CRS code
        to_station: Destination station CRS code
        timeout: Request timeout in seconds
    
    Returns:
        Raw JSON response from API, or None if request fails
    """
    try:
        url = f"https://mobicianrail.azurewebsites.net/departures/{from_station}/to/{to_station}"
        params = {"numRows": 10, "expand": "true"}
        
        response = requests.get(url, params=params, timeout=timeout)
        response.raise_for_status()
        return response.json()
    
    except Exception:
        return None
