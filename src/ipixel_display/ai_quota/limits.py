"""Hardcoded quota limits for various AI providers."""

from typing import Dict, Any

# Claude Max plan limits (from user's account at 5% usage)
# These are estimates and will be refined based on actual usage data
CLAUDE_MAX_LIMITS = {
    "5h_tokens": 2_000_000,  # 5-hour rolling window (estimate)
    "7d_tokens": 20_000_000,  # 7-day limit all models (estimate)
    "7d_sonnet_tokens": 10_000_000,  # 7-day Sonnet-specific (estimate)
}

# OpenAI Pro plan limits
OPENAI_PRO_LIMITS = {
    "tpm": 100_000,  # Tokens per minute (estimate)
    "rpm": 500,  # Requests per minute (estimate)
}

# GitHub Copilot limits (from user's 62.3% premium requests usage)
# Copilot has "unlimited" but tracks "premium requests" separately
COPILOT_LIMITS = {
    "premium_requests_monthly": 1000,  # Estimated based on 62.3% = ~623 requests
}

# Google Gemini Pro limits
GEMINI_PRO_LIMITS = {
    "tokens_per_day": 10_000_000,  # Estimate for Pro tier
}

# Provider display names
PROVIDER_NAMES = {
    "github-copilot": "GitHub Copilot",
    "anthropic": "Claude (Direct)",
    "anthropic-via-copilot": "Claude (via Copilot)",
    "openai": "OpenAI",
    "gemini": "Google Gemini",
    "opencode": "OpenCode (Free Models)",
}


def get_limits(provider: str) -> Dict[str, Any]:
    """Get quota limits for a provider."""
    limits_map = {
        "github-copilot": COPILOT_LIMITS,
        "anthropic": CLAUDE_MAX_LIMITS,
        "anthropic-via-copilot": CLAUDE_MAX_LIMITS,
        "openai": OPENAI_PRO_LIMITS,
        "gemini": GEMINI_PRO_LIMITS,
    }
    return limits_map.get(provider, {})


def get_provider_name(provider: str) -> str:
    """Get display name for provider."""
    return PROVIDER_NAMES.get(provider, provider.title())
