"""Claude (Anthropic) quota provider."""

from datetime import datetime, timezone
from typing import Optional
import aiohttp

from .base import QuotaProvider
from ..quota_types import UsageSnapshot, RateWindow
from ..auth_loader import get_anthropic_token


class ClaudeProvider(QuotaProvider):
    
    BASE_URL = "https://api.anthropic.com"
    USAGE_ENDPOINT = "/v1/messages"
    TIMEOUT = aiohttp.ClientTimeout(total=15)
    
    def __init__(self, api_key: Optional[str] = None):
        self._api_key = api_key or get_anthropic_token()
    
    @property
    def provider_id(self) -> str:
        return "claude"
    
    @property
    def display_name(self) -> str:
        return "Claude"
    
    async def fetch(self, session: aiohttp.ClientSession) -> UsageSnapshot:
        if not self._api_key:
            return UsageSnapshot(
                provider=self.provider_id,
                fetched_at=datetime.now(timezone.utc),
                windows=[],
                is_stale=False,
                error="ANTHROPIC_API_KEY not set"
            )
        
        try:
            headers = {
                "x-api-key": self._api_key,
                "anthropic-version": "2023-06-01",
            }
            
            async with session.head(
                f"{self.BASE_URL}{self.USAGE_ENDPOINT}",
                headers=headers,
                timeout=self.TIMEOUT
            ) as response:
                windows = []
                
                req_limit = response.headers.get("anthropic-ratelimit-requests-limit")
                req_remaining = response.headers.get("anthropic-ratelimit-requests-remaining")
                
                if req_limit and req_remaining:
                    windows.append(RateWindow(
                        name="requests",
                        limit=float(req_limit),
                        remaining=float(req_remaining),
                        used=float(req_limit) - float(req_remaining)
                    ))
                
                tokens_limit = response.headers.get("anthropic-ratelimit-tokens-limit")
                tokens_remaining = response.headers.get("anthropic-ratelimit-tokens-remaining")
                
                if tokens_limit and tokens_remaining:
                    windows.append(RateWindow(
                        name="tokens",
                        limit=float(tokens_limit),
                        remaining=float(tokens_remaining),
                        used=float(tokens_limit) - float(tokens_remaining)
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
