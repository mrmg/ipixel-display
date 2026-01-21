"""GitHub Copilot quota provider (stub - unsupported)."""

from datetime import datetime, timezone
import aiohttp

from .base import QuotaProvider
from ..quota_types import UsageSnapshot


class CopilotProvider(QuotaProvider):
    
    @property
    def provider_id(self) -> str:
        return "copilot"
    
    @property
    def display_name(self) -> str:
        return "Copilot"
    
    async def fetch(self, session: aiohttp.ClientSession) -> UsageSnapshot:
        return UsageSnapshot(
            provider=self.provider_id,
            fetched_at=datetime.now(timezone.utc),
            windows=[],
            is_stale=False,
            error="UNSUPPORTED"
        )
