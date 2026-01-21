"""Base provider interface for AI quota fetching."""

from abc import ABC, abstractmethod
import aiohttp
from ..quota_types import UsageSnapshot


class QuotaProvider(ABC):
    
    @property
    @abstractmethod
    def provider_id(self) -> str:
        pass
    
    @property
    @abstractmethod
    def display_name(self) -> str:
        pass
    
    @abstractmethod
    async def fetch(self, session: aiohttp.ClientSession) -> UsageSnapshot:
        pass
