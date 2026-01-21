"""OpenAI quota provider."""

from datetime import datetime, timezone
from typing import Optional
import aiohttp

from .base import QuotaProvider
from ..quota_types import UsageSnapshot, RateWindow
from ..auth_loader import get_openai_token


class OpenAIProvider(QuotaProvider):
    
    BASE_URL = "https://api.openai.com"
    USAGE_ENDPOINT = "/v1/usage"
    TIMEOUT = aiohttp.ClientTimeout(total=15)
    
    def __init__(self, api_key: Optional[str] = None):
        self._api_key = api_key or get_openai_token()
    
    @property
    def provider_id(self) -> str:
        return "openai"
    
    @property
    def display_name(self) -> str:
        return "OpenAI"
    
    async def fetch(self, session: aiohttp.ClientSession) -> UsageSnapshot:
        if not self._api_key:
            return UsageSnapshot(
                provider=self.provider_id,
                fetched_at=datetime.now(timezone.utc),
                windows=[],
                is_stale=False,
                error="OPENAI_API_KEY not set"
            )
        
        try:
            headers = {
                "Authorization": f"Bearer {self._api_key}",
                "Content-Type": "application/json",
            }
            
            async with session.get(
                f"{self.BASE_URL}{self.USAGE_ENDPOINT}",
                headers=headers,
                timeout=self.TIMEOUT
            ) as response:
                if response.status == 401:
                    return UsageSnapshot(
                        provider=self.provider_id,
                        fetched_at=datetime.now(timezone.utc),
                        windows=[],
                        is_stale=False,
                        error="ERR_AUTH"
                    )
                
                if response.status == 403:
                    return UsageSnapshot(
                        provider=self.provider_id,
                        fetched_at=datetime.now(timezone.utc),
                        windows=[],
                        is_stale=False,
                        error="ERR_FORBIDDEN"
                    )
                
                if response.status != 200:
                    return UsageSnapshot(
                        provider=self.provider_id,
                        fetched_at=datetime.now(timezone.utc),
                        windows=[],
                        is_stale=False,
                        error=f"HTTP_{response.status}"
                    )
                
                data = await response.json()
                
                windows = []
                
                if "data" in data and len(data["data"]) > 0:
                    latest = data["data"][0]
                    
                    if "n_requests" in latest:
                        windows.append(RateWindow(
                            name="requests",
                            used=float(latest.get("n_requests", 0))
                        ))
                    
                    if "n_context_tokens_total" in latest:
                        windows.append(RateWindow(
                            name="tokens",
                            used=float(latest.get("n_context_tokens_total", 0))
                        ))
                
                return UsageSnapshot(
                    provider=self.provider_id,
                    fetched_at=datetime.now(timezone.utc),
                    windows=windows,
                    is_stale=False,
                    error=None
                )
        
        except aiohttp.ClientError as e:
            return UsageSnapshot(
                provider=self.provider_id,
                fetched_at=datetime.now(timezone.utc),
                windows=[],
                is_stale=False,
                error=f"HTTP: {str(e)[:20]}"
            )
        except Exception as e:
            return UsageSnapshot(
                provider=self.provider_id,
                fetched_at=datetime.now(timezone.utc),
                windows=[],
                is_stale=False,
                error=f"ERR: {str(e)[:20]}"
            )
