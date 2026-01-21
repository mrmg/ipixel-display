import requests
import json
import time
from datetime import datetime
from typing import Dict, Optional, Any, List
from pathlib import Path

CACHE_DIR = Path.home() / ".cache" / "envoyer-monitor"
CACHE_FILE = CACHE_DIR / "deployments.json"
CACHE_MAX_AGE_SECONDS = 5 * 60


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
        json.dump(cache, f, indent=2)


def _get_cached(project_id: int) -> Optional[Dict]:
    cache = _load_cache()
    key = str(project_id)
    if key not in cache:
        return None
    entry = cache[key]
    cached_time = datetime.fromisoformat(entry.get("timestamp", ""))
    if (datetime.now() - cached_time).total_seconds() > CACHE_MAX_AGE_SECONDS:
        return None
    return entry.get("data")


def _set_cached(project_id: int, data: Dict):
    cache = _load_cache()
    key = str(project_id)
    cache[key] = {
        "timestamp": datetime.now().isoformat(),
        "data": data
    }
    _save_cache(cache)


class EnvoyerClient:
    def __init__(self, api_token: str, base_url: str = "https://envoyer.io/api"):
        self.api_token = api_token
        self.base_url = base_url
        self.session = requests.Session()
        self.session.headers.update({
            "Authorization": f"Bearer {api_token}",
            "Accept": "application/json",
            "Content-Type": "application/json"
        })

    def _handle_rate_limit(self, response: requests.Response):
        if response.status_code == 429:
            retry_after = response.headers.get("Retry-After", "30")
            try:
                wait_time = int(retry_after)
            except ValueError:
                wait_time = 30
            time.sleep(wait_time)
            return True
        return False

    def _request(self, method: str, endpoint: str, **kwargs) -> Optional[Dict]:
        url = f"{self.base_url}{endpoint}"
        max_retries = 3

        for attempt in range(max_retries):
            try:
                response = self.session.request(method, url, timeout=10, **kwargs)

                if self._handle_rate_limit(response):
                    continue

                response.raise_for_status()
                return response.json()

            except requests.exceptions.HTTPError as e:
                if e.response.status_code == 429 and attempt < max_retries - 1:
                    continue
                return None
            except requests.exceptions.RequestException:
                return None

        return None

    def get_projects(self) -> Optional[List[Dict[str, Any]]]:
        data = self._request("GET", "/projects")
        return data.get("projects", []) if data else None

    def get_latest_deployment(self, project_id: int, use_cache: bool = True) -> Optional[Dict[str, Any]]:
        if use_cache:
            cached = _get_cached(project_id)
            if cached:
                return cached

        data = self._request("GET", f"/projects/{project_id}/deployments")
        if not data:
            return None

        deployments = data.get("deployments", [])
        if not deployments:
            return None

        latest = deployments[0]
        _set_cached(project_id, latest)
        return latest

    def get_deployment_status(self, project_id: int, deployment_id: int) -> Optional[Dict[str, Any]]:
        return self._request("GET", f"/projects/{project_id}/deployments/{deployment_id}")

    def trigger_deployment(self, project_id: int) -> Optional[Dict[str, Any]]:
        return self._request("POST", f"/projects/{project_id}/deployments")

    def get_adaptive_poll_interval(self, project_id: int) -> int:
        deployment = self.get_latest_deployment(project_id, use_cache=True)
        if not deployment:
            return 30

        status = deployment.get("status", "").lower()
        deploying_states = ["pending", "deploying", "building", "uploading"]

        if status in deploying_states:
            return 5
        else:
            return 30
