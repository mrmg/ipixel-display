"""Data types for AI quota tracking.

Normalized data structures adapted from CodexBar for tracking AI provider usage quotas.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class RateWindow:
    """Represents a single rate limit or quota window.
    
    Examples:
        - Requests per minute (RPM)
        - Tokens per minute (TPM)
        - Monthly cost limit
        - Daily usage quota
    """
    
    name: str
    """Human-readable name (e.g., 'requests', 'tokens', 'cost')"""
    
    limit: Optional[float] = None
    """Maximum allowed value (None if unlimited)"""
    
    remaining: Optional[float] = None
    """Amount remaining in this window"""
    
    used: Optional[float] = None
    """Amount used in this window"""
    
    reset_at: Optional[datetime] = None
    """When this window resets (UTC)"""
    
    def get_used_percent(self) -> float:
        """Calculate usage percentage.
        
        Returns:
            Percentage used (0-100), or 0 if limit is unknown
        """
        if self.limit is None or self.limit == 0:
            return 0.0
        
        if self.used is not None:
            return min(100.0, (self.used / self.limit) * 100.0)
        
        if self.remaining is not None:
            return min(100.0, ((self.limit - self.remaining) / self.limit) * 100.0)
        
        return 0.0
    
    def get_remaining_percent(self) -> float:
        """Calculate remaining percentage.
        
        Returns:
            Percentage remaining (0-100)
        """
        return max(0.0, 100.0 - self.get_used_percent())


@dataclass
class UsageSnapshot:
    """Snapshot of usage data for a single provider at a point in time.
    
    Normalized across all providers to enable consistent display and caching.
    """
    
    provider: str
    """Provider identifier (e.g., 'claude', 'openai', 'copilot')"""
    
    fetched_at: datetime
    """When this snapshot was created (UTC)"""
    
    windows: list[RateWindow] = field(default_factory=list)
    """List of rate limit windows for this provider"""
    
    is_stale: bool = False
    """True if this is cached data from a failed refresh"""
    
    error: Optional[str] = None
    """Error message if fetch failed (only set when is_stale=True)"""
    
    meta: dict[str, str] = field(default_factory=dict)
    """Provider-specific metadata (plan name, org, currency, etc.)"""
    
    def get_primary_window(self) -> Optional[RateWindow]:
        """Get the primary/most important rate window for display.
        
        Returns:
            First window if available, None otherwise
        """
        return self.windows[0] if self.windows else None
    
    def get_secondary_window(self) -> Optional[RateWindow]:
        """Get the secondary rate window for display.
        
        Returns:
            Second window if available, None otherwise
        """
        return self.windows[1] if len(self.windows) > 1 else None
