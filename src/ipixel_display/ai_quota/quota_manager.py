"""Quota manager with caching and error handling."""

import os
from dataclasses import dataclass, field
from datetime import datetime, timezone, timedelta
from typing import Optional, Dict
import aiohttp

from .quota_types import UsageSnapshot
from .providers.base import QuotaProvider
from .providers.claude import ClaudeProvider
from .providers.openai import OpenAIProvider
from .providers.copilot import CopilotProvider


DEFAULT_TTL_MINUTES = 10


@dataclass
class CachedSnapshot:
    snapshot: UsageSnapshot
    cached_at: datetime
    failure_count: int = 0


class QuotaManager:
    
    def __init__(self, ttl_minutes: Optional[int] = None):
        self.ttl_minutes = ttl_minutes or int(os.getenv("AI_QUOTA_TTL_MINUTES", str(DEFAULT_TTL_MINUTES)))
        self._cache: Dict[str, CachedSnapshot] = {}
        self._session: Optional[aiohttp.ClientSession] = None
        
        self._providers: Dict[str, QuotaProvider] = {
            "claude": ClaudeProvider(),
            "openai": OpenAIProvider(),
            "copilot": CopilotProvider(),
        }
    
    async def _get_session(self) -> aiohttp.ClientSession:
        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession()
        return self._session
    
    async def close(self):
        if self._session and not self._session.closed:
            await self._session.close()
    
    def _is_cache_fresh(self, cached: CachedSnapshot) -> bool:
        age = datetime.now(timezone.utc) - cached.cached_at
        return age < timedelta(minutes=self.ttl_minutes)
    
    async def get(self, provider_id: str) -> UsageSnapshot:
        provider = self._providers.get(provider_id)
        if not provider:
            return UsageSnapshot(
                provider=provider_id,
                fetched_at=datetime.now(timezone.utc),
                windows=[],
                is_stale=False,
                error="UNKNOWN_PROVIDER"
            )
        
        cached = self._cache.get(provider_id)
        
        if cached and self._is_cache_fresh(cached):
            return cached.snapshot
        
        session = await self._get_session()
        
        try:
            snapshot = await provider.fetch(session)
            
            if snapshot.error is None:
                self._cache[provider_id] = CachedSnapshot(
                    snapshot=snapshot,
                    cached_at=datetime.now(timezone.utc),
                    failure_count=0
                )
                return snapshot
            else:
                if cached:
                    cached.failure_count += 1
                    return UsageSnapshot(
                        provider=snapshot.provider,
                        fetched_at=cached.snapshot.fetched_at,
                        windows=cached.snapshot.windows,
                        is_stale=True,
                        error=snapshot.error,
                        meta=cached.snapshot.meta
                    )
                else:
                    self._cache[provider_id] = CachedSnapshot(
                        snapshot=snapshot,
                        cached_at=datetime.now(timezone.utc),
                        failure_count=1
                    )
                    return snapshot
        
        except Exception as e:
            if cached:
                cached.failure_count += 1
                return UsageSnapshot(
                    provider=provider_id,
                    fetched_at=cached.snapshot.fetched_at,
                    windows=cached.snapshot.windows,
                    is_stale=True,
                    error=f"EXC: {str(e)[:15]}",
                    meta=cached.snapshot.meta
                )
            else:
                return UsageSnapshot(
                    provider=provider_id,
                    fetched_at=datetime.now(timezone.utc),
                    windows=[],
                    is_stale=False,
                    error=f"EXC: {str(e)[:15]}"
                )
    
    def get_provider_ids(self) -> list[str]:
        return list(self._providers.keys())
